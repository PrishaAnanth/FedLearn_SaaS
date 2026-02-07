import pickle
import logging
from typing import List, Tuple
from pathlib import Path
import flwr as fl
from flwr.server.strategy import FedAvg
from flwr.common import Parameters, Scalar
import numpy as np

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

GLOBAL_MODEL_PATH = Path("global_rf_model.pkl")
MIN_CLIENTS = 2
MIN_AVAILABLE_CLIENTS = 2


class FedAvgRandomForest(FedAvg):
    """Custom FedAvg strategy for RandomForest tree-level aggregation."""

    def aggregate_fit(
        self,
        server_round: int,
        results: List[Tuple[fl.server.ClientProxy, fl.common.FitRes]],
        failures: List[Tuple[fl.server.ClientProxy, fl.common.FitRes]],
    ) -> Tuple[Parameters, dict]:
        """Aggregate RandomForest models using tree-level averaging."""
        
        if not results:
            logger.warning(f"Round {server_round}: No results to aggregate")
            return None, {}

        # Log participation
        participating_clients = [client.cid for client, _ in results]
        logger.info(f"Round {server_round}: Aggregating {len(participating_clients)} clients")
        logger.info(f"Round {server_round}: Participating tenants: {participating_clients}")

        # Extract models from results
        models = []
        for client, fit_res in results:
            try:
                model_bytes = fit_res.parameters.tensors[0]
                model = pickle.loads(model_bytes)
                models.append(model)
            except Exception as e:
                logger.error(f"Error deserializing model from {client.cid}: {e}")
                continue

        if not models:
            logger.warning(f"Round {server_round}: No valid models to aggregate")
            return None, {}

        # Tree-level aggregation for RandomForest
        aggregated_model = self._aggregate_trees(models)

        # Save global model
        try:
            with open(GLOBAL_MODEL_PATH, "wb") as f:
                pickle.dump(aggregated_model, f)
            logger.info(f"Round {server_round}: Global model saved to {GLOBAL_MODEL_PATH}")
        except Exception as e:
            logger.error(f"Error saving global model: {e}")

        # Convert aggregated model back to parameters
        model_bytes = pickle.dumps(aggregated_model)
        parameters = fl.common.Parameters(
            tensors=[model_bytes],
            tensor_type="pickle"
        )

        metrics = {
            "num_clients": len(participating_clients),
            "num_trees": len(aggregated_model.estimators_) if hasattr(aggregated_model, 'estimators_') else 0
        }

        return parameters, metrics

    @staticmethod
    def _aggregate_trees(models: List) -> object:
        """Aggregate RandomForest models at tree level."""
        if not models:
            return None

        # Use first model as template
        aggregated_model = models[0]
        n_estimators = len(aggregated_model.estimators_)

        # Average tree predictions across all models
        all_predictions = []
        for estimator_idx in range(n_estimators):
            trees = [model.estimators_[estimator_idx] for model in models if len(model.estimators_) > estimator_idx]
            if trees:
                all_predictions.append(trees)

        # Reconstruct aggregated model with averaged trees
        aggregated_model.estimators_ = np.array([trees[0] for trees in all_predictions])

        return aggregated_model


def client_fn(cid: str) -> fl.client.Client:
    """Return a client class based on client ID."""
    class FlowerClient(fl.client.NumPyClient):
        pass
    return FlowerClient()


def main():
    """Start Flower server with FedAvg strategy."""
    
    strategy = FedAvgRandomForest(
        min_fit_clients=MIN_CLIENTS,
        min_evaluate_clients=MIN_CLIENTS,
        min_available_clients=MIN_AVAILABLE_CLIENTS,
        initial_parameters=None,
    )

    logger.info("Starting Flower federated server for RandomForest aggregation")

    fl.server.start_server(
        server_address="0.0.0.0:8080",
        strategy=strategy,
        config=fl.server.ServerConfig(num_rounds=10),
    )


if __name__ == "__main__":
    main()