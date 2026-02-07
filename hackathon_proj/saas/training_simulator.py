"""
Training Round Simulator for Federated Learning Platform

Simulates multi-round federated training with real-time progress updates.
Integrates orchestrator.py for tenant selection and federated_trainer.py for actual training.
"""

import time
import json
from typing import Dict, List, Generator
from datetime import datetime
import numpy as np

from orchestrator import Orchestrator, RoundState
from tenant_manager import TenantManager
from federated_trainer import FederatedTrainer
from client_data_handler import ClientDataManager
from model_registry import ModelRegistry
from differential_privacy import DifferentialPrivacy


class TrainingSimulator:
    """Simulates federated learning training rounds with real-time updates"""
    
    def __init__(
        self,
        data_manager: ClientDataManager,
        model_registry: ModelRegistry,
        tenant_manager: TenantManager = None,
        use_dp: bool = True,
        epsilon: float = 2.0
    ):
        self.data_manager = data_manager
        self.model_registry = model_registry
        self.tenant_manager = tenant_manager or TenantManager()
        self.use_dp = use_dp
        
        # Initialize orchestrator
        self.orchestrator = Orchestrator(
            tenant_manager=self.tenant_manager,
            min_quorum=2
        )
        
        # Initialize federated trainer
        self.trainer = FederatedTrainer(
            data_manager=data_manager,
            model_registry=model_registry,
            use_differential_privacy=use_dp,
            epsilon=epsilon,
            epsilon_per_round=0.1
        )
        
        self.round_history = []
    
    def simulate_rounds(
        self,
        num_rounds: int = 3,
        clients_per_round: int = 3,
        epochs: int = 10,
        learning_rate: float = 0.01
    ) -> Generator[Dict, None, None]:
        """
        Simulate multiple federated learning rounds with progress updates.
        
        Yields progress updates for each step of the training process.
        """
        # Initial setup message
        yield {
            "type": "setup",
            "message": "Initializing Federated Learning Simulation",
            "timestamp": datetime.now().isoformat(),
            "config": {
                "num_rounds": num_rounds,
                "clients_per_round": clients_per_round,
                "epochs": epochs,
                "learning_rate": learning_rate,
                "differential_privacy": self.use_dp,
                "epsilon": self.trainer.dp.budget.epsilon if self.trainer.dp else None
            }
        }
        
        # Get available clients from data manager
        yield {"type": "info", "message": "Loading client data..."}
        available_clients = list(self.data_manager.client_datasets.keys())
        
        yield {
            "type": "tenants_registered",
            "message": f"Found {len(available_clients)} clients with data",
            "tenants": available_clients,
            "timestamp": datetime.now().isoformat()
        }
        
        # Initialize global model
        yield {"type": "info", "message": "Initializing global model..."}
        self.trainer.initialize_global_model(n_features=10)
        
        yield {
            "type": "model_initialized",
            "message": "Global model initialized",
            "model_params": len(self.trainer.global_model.get_parameters()),
            "timestamp": datetime.now().isoformat()
        }
        
        # Run training rounds
        for round_num in range(1, num_rounds + 1):
            yield {
                "type": "round_start",
                "round_number": round_num,
                "message": f"Starting Round {round_num}/{num_rounds}",
                "timestamp": datetime.now().isoformat()
            }
            
            # Select random subset of clients for this round
            import random
            selected_clients = random.sample(
                available_clients,
                min(clients_per_round, len(available_clients))
            )
            
            yield {
                "type": "tenant_selection",
                "round_number": round_num,
                "selected_tenants": selected_clients,
                "available_tenants": len(available_clients),
                "selected_count": len(selected_clients),
                "timestamp": datetime.now().isoformat()
            }
            
            yield {
                "type": "training_start",
                "round_number": round_num,
                "num_clients": len(selected_clients),
                "message": f"Training on {len(selected_clients)} clients",
                "timestamp": datetime.now().isoformat()
            }
            
            # Prepare client batch
            selected_clients = selected_clients  # Already have the client_ids
            
            # Run training round
            result = self.trainer.run_training_round(
                selected_clients=selected_clients,
                epochs=epochs,
                learning_rate=learning_rate
            )
                
            # Yield training results
            yield {
                "type": "round_complete",
                "round_number": round_num,
                "results": {
                    "model_version": f"v{result.round_number}",
                    "metrics_before": {
                        "loss": result.global_loss_before,
                        "mae": result.global_mae_before
                    },
                    "metrics_after": {
                        "loss": result.global_loss_after,
                        "mae": result.global_mae_after
                    },
                    "improvement": {
                        "loss_delta": result.global_loss_after - result.global_loss_before,
                        "mae_delta": result.global_mae_after - result.global_mae_before
                    },
                    "clients_trained": len(result.client_results),
                    "privacy_budget_remaining": result.privacy_budget_remaining
                },
                "timestamp": datetime.now().isoformat()
            }
            
            # Store round history
            self.round_history.append({
                "round_number": round_num,
                "selected_clients": selected_clients,
                "result": result
            })
        
        # Final summary
        yield {
            "type": "simulation_complete",
            "message": f"Simulation completed: {num_rounds} rounds",
            "summary": {
                "total_rounds": num_rounds,
                "final_model_version": f"v{self.round_history[-1]['result'].round_number}" if self.round_history else None,
                "privacy_budget_consumed": (
                    self.trainer.dp.budget.epsilon - self.round_history[-1]["result"].privacy_budget_remaining
                    if self.use_dp and self.round_history else 0
                ),
                "total_client_updates": sum(
                    len(r["result"].client_results) for r in self.round_history
                )
            },
            "timestamp": datetime.now().isoformat()
        }
    
    def _register_tenants_from_clients(self) -> List[str]:
        """Register all clients from data manager as tenants in orchestrator"""
        registered = []
        
        for client_id in self.data_manager.client_datasets.keys():
            # Register in tenant manager if not already registered
            if client_id not in [t.tenant_id for t in self.tenant_manager.list_tenants()]:
                self.tenant_manager.create_tenant(
                    tenant_id=client_id,
                    tenant_name=f"Client {client_id}",
                    metadata={"type": "federated_client"}
                )
            registered.append(client_id)
        
        return registered
    
    def get_simulation_summary(self) -> Dict:
        """Get summary of completed simulation"""
        if not self.round_history:
            return {"error": "No simulation run yet"}
        
        return {
            "total_rounds": len(self.round_history),
            "rounds": [
                {
                    "round_number": r["round_number"],
                    "selected_tenants": r["selected_tenants"],
                    "model_version": r["result"].model_version,
                    "metrics_improvement": {
                        "loss_delta": r["result"].metrics_after['loss'] - r["result"].metrics_before['loss'],
                        "mae_delta": r["result"].metrics_after['mae'] - r["result"].metrics_before['mae']
                    }
                }
                for r in self.round_history
            ]
        }


# Testing function
if __name__ == "__main__":
    print("=" * 70)
    print("FEDERATED LEARNING TRAINING SIMULATOR - TEST")
    print("=" * 70)
    
    # Setup
    print("\n[1/4] Setting up components...")
    data_manager = ClientDataManager()
    registry = ModelRegistry(registry_path="./model_registry")
    
    # Add sample client data
    print("\n[2/4] Adding sample client data...")
    np.random.seed(42)
    
    # Create synthetic data with proper structure
    # True model: y = 2*x1 + 3*x2 - x3 + noise
    true_weights = np.array([2.0, 3.0, -1.0, 0.5, -0.5, 0.3, -0.2, 0.1, 0.05, -0.03])
    
    for i, client_id in enumerate(['hospital_a', 'hospital_b', 'hospital_c', 'hospital_d']):
        num_samples = np.random.randint(80, 120)
        # Generate features
        features = np.random.randn(num_samples, 10)
        # Generate labels correlated to features using true model
        labels = features @ true_weights + np.random.randn(num_samples) * 0.5
        data_manager.ingest_client_data(client_id, features, labels)
        print(f"  OK {client_id}: {num_samples} samples")
    
    # Create simulator
    print("\n[3/4] Creating simulator...")
    simulator = TrainingSimulator(
        data_manager=data_manager,
        model_registry=registry,
        use_dp=True,
        epsilon=2.0
    )
    
    # Run simulation
    print("\n[4/4] Running simulation...\n")
    print("=" * 70)
    
    for update in simulator.simulate_rounds(num_rounds=3, clients_per_round=3):
        if update["type"] == "setup":
            print(f"\nSetup: {update['message']}")
            print(f"   Config: {json.dumps(update['config'], indent=2)}")
        
        elif update["type"] == "tenants_registered":
            print(f"\nTenants: {update['message']}: {', '.join(update['tenants'])}")
        
        elif update["type"] == "model_initialized":
            print(f"\nModel: {update['message']} ({update['model_params']} parameters)")
        
        elif update["type"] == "round_start":
            print(f"\n{'=' * 70}")
            print(f"ROUND {update['round_number']}")
            print("=" * 70)
        
        elif update["type"] == "tenant_selection":
            print(f"\nSelected: {', '.join(update['selected_tenants'])}")
            print(f"  Available: {update['available_tenants']}, Selected: {update['selected_count']}")
        
        elif update["type"] == "training_start":
            print(f"\n{update['message']}")
        
        elif update["type"] == "round_complete":
            results = update['results']
            print(f"\nRound {update['round_number']} Complete:")
            print(f"  Model Version: {results['model_version']}")
            print(f"  Loss: {results['metrics_before']['loss']:.4f} → {results['metrics_after']['loss']:.4f}")
            print(f"  MAE:  {results['metrics_before']['mae']:.4f} → {results['metrics_after']['mae']:.4f}")
            if results['privacy_budget_remaining'] is not None:
                print(f"  Privacy Budget Remaining: {results['privacy_budget_remaining']:.2f}")
        
        elif update["type"] == "simulation_complete":
            print(f"\n{'=' * 70}")
            print(f"COMPLETE: {update['message']}")
            print(f"\nSummary:")
            print(f"  Total Rounds: {update['summary']['total_rounds']}")
            print(f"  Final Model: {update['summary']['final_model_version']}")
            print(f"  Total Client Updates: {update['summary']['total_client_updates']}")
            if update['summary']['privacy_budget_consumed'] > 0:
                print(f"  Privacy Budget Consumed: {update['summary']['privacy_budget_consumed']:.2f}")
            print("=" * 70)
        
        elif update["type"] == "info":
            print(f"  Info: {update['message']}")
        
        elif update["type"] == "error":
            print(f"\nERROR: {update['message']}")
    
    print("\nTest complete!")
