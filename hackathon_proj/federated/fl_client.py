import os
import pickle
import numpy as np
import pandas as pd
import flwr as fl
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score
import sys
from saas.tenant_manager import TenantManager
from saas.auth import authenticate_tenant
import argparse

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


class FactoryTenantClient(fl.client.NumPyClient):
    def __init__(self, tenant_id: str, data_path: str):
        """
        Initialize Flower federated client for factory tenant.
        
        Args:
            tenant_id: Unique tenant identifier
            data_path: Path to tenant-specific CSV data
        """
        self.tenant_id = tenant_id
        self.data_path = data_path
        self.model = RandomForestRegressor(n_estimators=50, random_state=42)
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None
        self.auth_token = None
        
        # Feature and target columns
        self.features = ['temperature', 'vibration', 'pressure', 'rpm', 'load', 'hours_used']
        self.target = 'RUL'
        
        self._load_data()
        self._authenticate()
    
    def _load_data(self) -> None:
        """Load and preprocess tenant-specific CSV data."""
        if not os.path.exists(self.data_path):
            raise FileNotFoundError(f"Data file not found: {self.data_path}")
        
        df = pd.read_csv(self.data_path)
        
        # Validate required columns
        required_cols = self.features + [self.target]
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing columns: {missing_cols}")
        
        # Extract features and target
        X = df[self.features].fillna(0).astype(np.float32)
        y = df[self.target].astype(np.float32)
        
        # Split data locally
        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        print(f"[{self.tenant_id}] Data loaded: {len(self.X_train)} training, {len(self.X_test)} test samples")
    
    def _authenticate(self) -> None:
        """Authenticate tenant before participating in federation."""
        try:
            self.auth_token = authenticate_tenant(self.tenant_id)
            print(f"[{self.tenant_id}] Authentication successful")
        except Exception as e:
            print(f"[{self.tenant_id}] Authentication failed: {e}")
            raise
    
    def get_parameters(self, config):
        """Return model parameters as a list of NumPy arrays."""
        # Get RandomForestRegressor parameters (tree structure is not directly serializable)
        # Instead, return model weights (feature importances and basic metadata)
        return [np.array(self.model.feature_importances_)]
    
    def fit(self, parameters, config):
        """Train model locally on tenant data."""
        # Train the model
        self.model.fit(self.X_train, self.y_train)
        
        # Evaluate locally
        y_pred = self.model.predict(self.X_test)
        mse = mean_squared_error(self.y_test, y_pred)
        r2 = r2_score(self.y_test, y_pred)
        
        print(f"[{self.tenant_id}] Training complete - MSE: {mse:.4f}, R2: {r2:.4f}")
        
        return self.get_parameters(config), len(self.X_train), {"mse": float(mse), "r2": float(r2)}
    
    def evaluate(self, parameters, config):
        """Evaluate model on tenant test data (never sharing raw data)."""
        y_pred = self.model.predict(self.X_test)
        mse = mean_squared_error(self.y_test, y_pred)
        r2 = r2_score(self.y_test, y_pred)
        
        print(f"[{self.tenant_id}] Evaluation - MSE: {mse:.4f}, R2: {r2:.4f}")
        
        return float(mse), len(self.X_test), {"mse": float(mse), "r2": float(r2)}


def start_client(tenant_id: str, server_address: str, data_path: str) -> None:
    """
    Start Flower federated client for factory tenant.
    
    Args:
        tenant_id: Unique tenant identifier
        server_address: Flower server address (e.g., "localhost:8080")
        data_path: Path to tenant CSV data
    """
    client = FactoryTenantClient(tenant_id=tenant_id, data_path=data_path)
    
    # Connect to Flower server
    fl.client.start_numpy_client(
        server_address=server_address,
        client=client
    )


if __name__ == "__main__":
    
    parser = argparse.ArgumentParser(description="Flower Federated Learning Client for Factory Tenant")
    parser.add_argument("--tenant-id", required=True, help="Tenant ID")
    parser.add_argument("--data-path", required=True, help="Path to tenant CSV data")
    parser.add_argument("--server", default="localhost:8080", help="Flower server address")
    
    args = parser.parse_args()
    
    start_client(tenant_id=args.tenant_id, server_address=args.server, data_path=args.data_path)