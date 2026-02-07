"""
Federated Learning Client Data Handler

Handles client data ingestion, validation, and storage for federated training.
Supports multiple clients submitting training data securely.
"""

import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import json
from pathlib import Path
import hashlib


@dataclass
class ClientDataset:
    """Represents a client's local dataset"""
    client_id: str
    features: np.ndarray  # X data
    labels: np.ndarray    # y data
    timestamp: datetime
    data_hash: str  # SHA256 hash for integrity
    num_samples: int
    num_features: int
    metadata: Dict = field(default_factory=dict)
    
    def validate(self) -> bool:
        """Validate dataset integrity"""
        if self.features.shape[0] != self.labels.shape[0]:
            return False
        if self.features.shape[0] != self.num_samples:
            return False
        if self.features.shape[1] != self.num_features:
            return False
        return True
    
    def get_stats(self) -> Dict:
        """Get dataset statistics"""
        return {
            "num_samples": self.num_samples,
            "num_features": self.num_features,
            "feature_mean": float(np.mean(self.features)),
            "feature_std": float(np.std(self.features)),
            "label_distribution": {
                "mean": float(np.mean(self.labels)),
                "std": float(np.std(self.labels)),
                "min": float(np.min(self.labels)),
                "max": float(np.max(self.labels))
            }
        }


class ClientDataManager:
    """Manages client datasets for federated learning"""
    
    def __init__(self, storage_path: Path = Path("./client_data")):
        """
        Initialize client data manager
        
        Args:
            storage_path: Directory to store client datasets
        """
        self.storage_path = storage_path
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.client_datasets: Dict[str, ClientDataset] = {}
        self.submission_log: List[Dict] = []
    
    def compute_data_hash(self, features: np.ndarray, labels: np.ndarray) -> str:
        """Compute SHA256 hash of dataset for integrity"""
        combined = np.concatenate([features.flatten(), labels.flatten()])
        return hashlib.sha256(combined.tobytes()).hexdigest()
    
    def ingest_client_data(
        self,
        client_id: str,
        features: np.ndarray,
        labels: np.ndarray,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Ingest data from a client
        
        Args:
            client_id: Unique client identifier
            features: Feature matrix (n_samples, n_features)
            labels: Target labels (n_samples,)
            metadata: Optional metadata about the dataset
        
        Returns:
            Dict with ingestion status and dataset info
        """
        # Validate input shapes
        if features.shape[0] != labels.shape[0]:
            raise ValueError(f"Shape mismatch: features {features.shape[0]} != labels {labels.shape[0]}")
        
        if len(features.shape) != 2:
            raise ValueError(f"Features must be 2D array, got shape {features.shape}")
        
        # Compute hash
        data_hash = self.compute_data_hash(features, labels)
        
        # Create dataset object
        dataset = ClientDataset(
            client_id=client_id,
            features=features,
            labels=labels,
            timestamp=datetime.now(),
            data_hash=data_hash,
            num_samples=features.shape[0],
            num_features=features.shape[1],
            metadata=metadata or {}
        )
        
        # Validate
        if not dataset.validate():
            raise ValueError("Dataset validation failed")
        
        # Store in memory
        self.client_datasets[client_id] = dataset
        
        # Log submission
        log_entry = {
            "client_id": client_id,
            "timestamp": dataset.timestamp.isoformat(),
            "num_samples": dataset.num_samples,
            "num_features": dataset.num_features,
            "data_hash": data_hash[:16] + "..."  # Truncate for log
        }
        self.submission_log.append(log_entry)
        
        # Save to disk
        self._save_dataset(dataset)
        
        return {
            "status": "success",
            "client_id": client_id,
            "num_samples": dataset.num_samples,
            "num_features": dataset.num_features,
            "data_hash": data_hash[:16] + "...",
            "statistics": dataset.get_stats()
        }
    
    def get_client_data(self, client_id: str) -> Optional[ClientDataset]:
        """Retrieve a client's dataset"""
        return self.client_datasets.get(client_id)
    
    def get_all_client_ids(self) -> List[str]:
        """Get list of all clients with data"""
        return list(self.client_datasets.keys())
    
    def get_aggregated_stats(self) -> Dict:
        """Get statistics across all clients"""
        if not self.client_datasets:
            return {
                "total_clients": 0,
                "total_samples": 0,
                "avg_samples_per_client": 0
            }
        
        total_samples = sum(d.num_samples for d in self.client_datasets.values())
        
        return {
            "total_clients": len(self.client_datasets),
            "total_samples": total_samples,
            "avg_samples_per_client": total_samples / len(self.client_datasets),
            "client_sample_distribution": {
                client_id: dataset.num_samples 
                for client_id, dataset in self.client_datasets.items()
            }
        }
    
    def prepare_federated_batch(
        self,
        selected_clients: List[str]
    ) -> Dict[str, ClientDataset]:
        """
        Prepare data for selected clients in a federated round
        
        Args:
            selected_clients: List of client IDs to include
        
        Returns:
            Dict mapping client_id to their dataset
        """
        batch = {}
        for client_id in selected_clients:
            if client_id in self.client_datasets:
                batch[client_id] = self.client_datasets[client_id]
            else:
                print(f"Warning: Client {client_id} has no data available")
        
        return batch
    
    def _save_dataset(self, dataset: ClientDataset) -> None:
        """Save dataset to disk (metadata only for security)"""
        client_dir = self.storage_path / dataset.client_id
        client_dir.mkdir(parents=True, exist_ok=True)
        
        # Save metadata (not the actual data for privacy)
        metadata_path = client_dir / "metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump({
                "client_id": dataset.client_id,
                "timestamp": dataset.timestamp.isoformat(),
                "num_samples": dataset.num_samples,
                "num_features": dataset.num_features,
                "data_hash": dataset.data_hash,
                "metadata": dataset.metadata,
                "statistics": dataset.get_stats()
            }, f, indent=2)
    
    def get_submission_log(self) -> List[Dict]:
        """Get log of all data submissions"""
        return self.submission_log


# Simple Linear Regression Model for demonstration
class SimpleLinearModel:
    """Simple linear regression model for federated learning demo"""
    
    def __init__(self, n_features: int):
        """Initialize with random weights"""
        self.weights = np.random.randn(n_features) * 0.01
        self.bias = 0.0
        self.n_features = n_features
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions"""
        return X @ self.weights + self.bias
    
    def compute_loss(self, X: np.ndarray, y: np.ndarray) -> float:
        """Compute MSE loss"""
        predictions = self.predict(X)
        return float(np.mean((predictions - y) ** 2))
    
    def compute_mae(self, X: np.ndarray, y: np.ndarray) -> float:
        """Compute MAE"""
        predictions = self.predict(X)
        return float(np.mean(np.abs(predictions - y)))
    
    def compute_gradients(
        self,
        X: np.ndarray,
        y: np.ndarray
    ) -> Dict[str, np.ndarray]:
        """Compute gradients for local training"""
        n_samples = X.shape[0]
        predictions = self.predict(X)
        error = predictions - y
        
        # Gradient of MSE w.r.t. weights and bias
        grad_weights = (2.0 / n_samples) * (X.T @ error)
        grad_bias = (2.0 / n_samples) * np.sum(error)
        
        return {
            "weights": grad_weights,
            "bias": np.array([grad_bias])
        }
    
    def local_update(
        self,
        X: np.ndarray,
        y: np.ndarray,
        learning_rate: float = 0.01,
        epochs: int = 1
    ) -> Dict:
        """Perform local SGD updates"""
        initial_loss = self.compute_loss(X, y)
        initial_mae = self.compute_mae(X, y)
        
        for _ in range(epochs):
            gradients = self.compute_gradients(X, y)
            self.weights -= learning_rate * gradients["weights"]
            self.bias -= learning_rate * gradients["bias"][0]
        
        final_loss = self.compute_loss(X, y)
        final_mae = self.compute_mae(X, y)
        
        return {
            "initial_loss": initial_loss,
            "final_loss": final_loss,
            "initial_mae": initial_mae,
            "final_mae": final_mae,
            "loss_improvement": initial_loss - final_loss,
            "mae_improvement": initial_mae - final_mae
        }
    
    def get_parameters(self) -> Dict[str, np.ndarray]:
        """Get model parameters"""
        return {
            "weights": self.weights.copy(),
            "bias": np.array([self.bias])
        }
    
    def set_parameters(self, params: Dict[str, np.ndarray]) -> None:
        """Set model parameters"""
        self.weights = params["weights"].copy()
        self.bias = float(params["bias"][0])


# Example usage
if __name__ == "__main__":
    print("=" * 60)
    print("Client Data Manager - Federated Learning")
    print("=" * 60)
    
    # Initialize manager
    manager = ClientDataManager()
    
    # Simulate 5 clients submitting data
    np.random.seed(42)
    for i in range(5):
        client_id = f"hospital_{chr(97 + i)}"  # hospital_a, hospital_b, ...
        
        # Generate synthetic data (different distribution per client)
        n_samples = np.random.randint(50, 200)
        n_features = 10
        
        X = np.random.randn(n_samples, n_features) + i * 0.5  # Different mean per client
        y = X @ np.random.randn(n_features) + np.random.randn(n_samples) * 0.1
        
        # Ingest data
        result = manager.ingest_client_data(
            client_id=client_id,
            features=X,
            labels=y,
            metadata={"location": f"Region {i+1}", "type": "hospital"}
        )
        
        print(f"\n✓ {client_id}:")
        print(f"  Samples: {result['num_samples']}")
        print(f"  Features: {result['num_features']}")
        print(f"  Hash: {result['data_hash']}")
    
    # Get aggregated statistics
    stats = manager.get_aggregated_stats()
    print(f"\n{'='*60}")
    print(f"Aggregated Statistics:")
    print(f"  Total clients: {stats['total_clients']}")
    print(f"  Total samples: {stats['total_samples']}")
    print(f"  Avg samples/client: {stats['avg_samples_per_client']:.1f}")
    
    # Prepare federated batch
    selected = ["hospital_a", "hospital_b", "hospital_c"]
    batch = manager.prepare_federated_batch(selected)
    print(f"\n{'='*60}")
    print(f"Federated Batch Prepared:")
    print(f"  Selected clients: {len(batch)}")
    for client_id, dataset in batch.items():
        print(f"  - {client_id}: {dataset.num_samples} samples")
    
    print(f"\n{'='*60}")
    print("✓ Client Data Management Complete")
    print("=" * 60)
