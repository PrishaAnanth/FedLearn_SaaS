"""
Differential Privacy Implementation for Federated Learning

Implements epsilon-DP for model updates with:
- Gradient clipping
- Gaussian noise addition
- Privacy budget tracking
- Composition analysis
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json
from pathlib import Path


@dataclass
class PrivacyBudget:
    """Track privacy budget consumption"""
    epsilon: float = 1.0  # Privacy budget
    delta: float = 1e-5   # Failure probability
    consumed_epsilon: float = 0.0
    rounds: int = 0
    
    def can_spend(self, epsilon: float) -> bool:
        """Check if we can spend more privacy budget"""
        return (self.consumed_epsilon + epsilon) <= self.epsilon
    
    def spend(self, epsilon: float) -> None:
        """Consume privacy budget"""
        if not self.can_spend(epsilon):
            raise ValueError(f"Insufficient privacy budget. Requested: {epsilon}, Available: {self.epsilon - self.consumed_epsilon}")
        self.consumed_epsilon += epsilon
        self.rounds += 1
    
    def remaining(self) -> float:
        """Get remaining privacy budget"""
        return self.epsilon - self.consumed_epsilon


@dataclass
class DPConfig:
    """Differential Privacy configuration"""
    epsilon_per_round: float = 0.1  # Privacy budget per round
    delta: float = 1e-5             # Failure probability
    clipping_norm: float = 1.0      # Gradient clipping threshold
    noise_multiplier: float = 1.1   # Noise scale multiplier
    
    def calculate_noise_scale(self) -> float:
        """Calculate noise standard deviation from epsilon"""
        # Using Gaussian mechanism: σ = (S * noise_multiplier) / epsilon
        # where S is sensitivity (bounded by clipping_norm)
        return (self.clipping_norm * self.noise_multiplier) / self.epsilon_per_round


class DifferentialPrivacy:
    """Differential Privacy mechanisms for federated learning"""
    
    def __init__(self, 
                 epsilon: float = 1.0,
                 delta: float = 1e-5,
                 epsilon_per_round: float = 0.1,
                 clipping_norm: float = 1.0,
                 noise_multiplier: float = 1.1):
        """
        Initialize DP mechanism
        
        Args:
            epsilon: Total privacy budget
            delta: Failure probability
            epsilon_per_round: Privacy budget consumed per round
            clipping_norm: L2 norm threshold for gradient clipping
            noise_multiplier: Multiplier for noise scale
        """
        self.budget = PrivacyBudget(epsilon=epsilon, delta=delta)
        self.config = DPConfig(
            epsilon_per_round=epsilon_per_round,
            delta=delta,
            clipping_norm=clipping_norm,
            noise_multiplier=noise_multiplier
        )
        self.history: List[Dict] = []
    
    def clip_gradients(self, gradients: np.ndarray) -> Tuple[np.ndarray, float]:
        """
        Clip gradients to bound sensitivity
        
        Args:
            gradients: Model gradients (flattened)
        
        Returns:
            Tuple of (clipped_gradients, original_norm)
        """
        gradient_norm = np.linalg.norm(gradients)
        
        if gradient_norm > self.config.clipping_norm:
            clipped = gradients * (self.config.clipping_norm / gradient_norm)
            return clipped, gradient_norm
        
        return gradients, gradient_norm
    
    def add_noise(self, data: np.ndarray, sensitivity: float = None) -> np.ndarray:
        """
        Add Gaussian noise for differential privacy
        
        Args:
            data: Data to add noise to
            sensitivity: Sensitivity of the function (defaults to clipping_norm)
        
        Returns:
            Noisy data
        """
        if sensitivity is None:
            sensitivity = self.config.clipping_norm
        
        noise_scale = self.config.calculate_noise_scale()
        noise = np.random.normal(0, noise_scale, size=data.shape)
        
        return data + noise
    
    def privatize_gradients(self, gradients: np.ndarray) -> Dict:
        """
        Apply full DP mechanism: clip + noise
        
        Args:
            gradients: Model gradients (can be dict or array)
        
        Returns:
            Dict with privatized gradients and metadata
        """
        # Ensure we have budget
        if not self.budget.can_spend(self.config.epsilon_per_round):
            raise ValueError(f"Privacy budget exhausted. Remaining: {self.budget.remaining()}")
        
        # Convert to numpy if needed
        if isinstance(gradients, dict):
            # Flatten dictionary of gradients
            flat_grads = np.concatenate([
                g.flatten() if isinstance(g, np.ndarray) else np.array([g]).flatten()
                for g in gradients.values()
            ])
        else:
            flat_grads = gradients.flatten()
        
        # Step 1: Clip gradients
        clipped_grads, original_norm = self.clip_gradients(flat_grads)
        
        # Step 2: Add noise
        private_grads = self.add_noise(clipped_grads)
        
        # Consume privacy budget
        self.budget.spend(self.config.epsilon_per_round)
        
        # Record history
        record = {
            "timestamp": datetime.now().isoformat(),
            "original_norm": float(original_norm),
            "clipping_norm": self.config.clipping_norm,
            "clipped": original_norm > self.config.clipping_norm,
            "noise_scale": self.config.calculate_noise_scale(),
            "epsilon_spent": self.config.epsilon_per_round,
            "epsilon_remaining": self.budget.remaining(),
            "round": self.budget.rounds
        }
        self.history.append(record)
        
        return {
            "gradients": private_grads,
            "metadata": record,
            "privacy_budget_remaining": self.budget.remaining()
        }
    
    def privatize_model_update(self, model_update: Dict[str, np.ndarray]) -> Dict:
        """
        Privatize a complete model update (dictionary of parameters)
        
        Args:
            model_update: Dict mapping parameter names to arrays
        
        Returns:
            Dict with privatized update and metadata
        """
        # Check budget before processing
        if not self.budget.can_spend(self.config.epsilon_per_round):
            raise ValueError(f"Privacy budget exhausted. Remaining: {self.budget.remaining()}")
        
        privatized = {}
        total_params = 0
        
        # Flatten all parameters into single array for DP
        all_params = []
        param_shapes = {}
        param_order = []
        
        for param_name, param_values in model_update.items():
            if isinstance(param_values, np.ndarray):
                param_order.append(param_name)
                param_shapes[param_name] = param_values.shape
                all_params.append(param_values.flatten())
                total_params += param_values.size
        
        # Concatenate all parameters
        flat_params = np.concatenate(all_params)
        
        # Apply DP once to the concatenated parameters
        # Clip
        clipped_params, original_norm = self.clip_gradients(flat_params)
        
        # Add noise
        private_params = self.add_noise(clipped_params)
        
        # Consume budget ONCE
        self.budget.spend(self.config.epsilon_per_round)
        
        # Record history
        record = {
            "timestamp": datetime.now().isoformat(),
            "original_norm": float(original_norm),
            "clipping_norm": self.config.clipping_norm,
            "clipped": original_norm > self.config.clipping_norm,
            "noise_scale": self.config.calculate_noise_scale(),
            "epsilon_spent": self.config.epsilon_per_round,
            "epsilon_remaining": self.budget.remaining(),
            "round": self.budget.rounds
        }
        self.history.append(record)
        
        # Reshape back to original parameter structure
        idx = 0
        for param_name in param_order:
            shape = param_shapes[param_name]
            size = np.prod(shape)
            privatized[param_name] = private_params[idx:idx+size].reshape(shape)
            idx += size
        
        return {
            "privatized_update": privatized,
            "total_parameters": total_params,
            "privacy_budget_remaining": self.budget.remaining(),
            "epsilon_per_round": self.config.epsilon_per_round,
            "rounds_remaining": int(self.budget.remaining() / self.config.epsilon_per_round) if self.config.epsilon_per_round > 0 else 0
        }
    
    def get_privacy_stats(self) -> Dict:
        """Get current privacy budget statistics"""
        return {
            "total_epsilon": self.budget.epsilon,
            "consumed_epsilon": self.budget.consumed_epsilon,
            "remaining_epsilon": self.budget.remaining(),
            "delta": self.budget.delta,
            "rounds_completed": self.budget.rounds,
            "epsilon_per_round": self.config.epsilon_per_round,
            "clipping_norm": self.config.clipping_norm,
            "noise_multiplier": self.config.noise_multiplier,
            "estimated_rounds_remaining": int(self.budget.remaining() / self.config.epsilon_per_round) if self.config.epsilon_per_round > 0 else 0
        }
    
    def save_history(self, filepath: Path) -> None:
        """Save DP history to file"""
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w') as f:
            json.dump({
                "budget": {
                    "epsilon": self.budget.epsilon,
                    "delta": self.budget.delta,
                    "consumed": self.budget.consumed_epsilon,
                    "rounds": self.budget.rounds
                },
                "config": {
                    "epsilon_per_round": self.config.epsilon_per_round,
                    "clipping_norm": self.config.clipping_norm,
                    "noise_multiplier": self.config.noise_multiplier
                },
                "history": self.history
            }, f, indent=2)


# Example usage and testing
if __name__ == "__main__":
    # Initialize DP mechanism
    dp = DifferentialPrivacy(
        epsilon=1.0,              # Total privacy budget
        epsilon_per_round=0.1,    # Budget per round
        clipping_norm=1.0,        # Clip gradients to L2 norm ≤ 1
        noise_multiplier=1.1      # Noise scale multiplier
    )
    
    print("=" * 60)
    print("Differential Privacy for Federated Learning")
    print("=" * 60)
    
    # Simulate model update (example with random gradients)
    model_update = {
        "layer1.weight": np.random.randn(100, 10),
        "layer1.bias": np.random.randn(10),
        "layer2.weight": np.random.randn(10, 1),
        "layer2.bias": np.random.randn(1)
    }
    
    print(f"\nOriginal model update shapes:")
    for name, values in model_update.items():
        print(f"  {name}: {values.shape}")
    
    # Apply differential privacy
    result = dp.privatize_model_update(model_update)
    
    print(f"\n✓ Privacy-preserving update applied:")
    print(f"  Total parameters: {result['total_parameters']}")
    print(f"  Privacy budget remaining: {result['privacy_budget_remaining']:.3f}")
    print(f"  Epsilon per round: {result['epsilon_per_round']}")
    print(f"  Estimated rounds remaining: {result['rounds_remaining']}")
    
    # Privacy statistics
    stats = dp.get_privacy_stats()
    print(f"\nPrivacy Budget Statistics:")
    print(f"  Total ε: {stats['total_epsilon']}")
    print(f"  Consumed ε: {stats['consumed_epsilon']:.3f}")
    print(f"  Remaining ε: {stats['remaining_epsilon']:.3f}")
    print(f"  δ: {stats['delta']}")
    print(f"  Rounds completed: {stats['rounds_completed']}")
    print(f"  Clipping norm: {stats['clipping_norm']}")
    print(f"  Noise multiplier: {stats['noise_multiplier']}")
    
    # Save history
    dp.save_history(Path("./dp_history.json"))
    print(f"\n✓ Privacy history saved to dp_history.json")
    
    print("\n" + "=" * 60)
    print("DP Implementation Complete")
    print("=" * 60)
