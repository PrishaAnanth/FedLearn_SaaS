from typing import Dict, List, Tuple
import numpy as np
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

class ExplainableRFAggregator:
    """Aggregates federated RandomForest models with explainability tracking."""
    
    def __init__(self, model_type: str = "classifier"):
        self.model_type = model_type
        self.tenant_contributions: Dict[str, List[int]] = {}
        self.aggregated_model = None
        self.feature_importances_ = None
        self.n_features_ = None
        
    def aggregate(
        self,
        client_models: Dict[str, RandomForestClassifier],
        feature_names: List[str] = None
    ) -> RandomForestClassifier:
        """
        Merge trees from client models without retraining.
        
        Args:
            client_models: Dict mapping tenant_id to fitted RandomForest
            feature_names: Optional feature names for explainability
            
        Returns:
            Aggregated RandomForest model
        """
        if not client_models:
            raise ValueError("No client models provided")
        
        self.n_features_ = client_models[list(client_models.keys())[0]].n_features_in_
        all_trees = []
        importances_list = []
        tree_count = 0
        
        # Merge trees and track contributions
        for tenant_id, model in client_models.items():
            n_trees = model.n_estimators
            self.tenant_contributions[tenant_id] = list(range(tree_count, tree_count + n_trees))
            
            all_trees.extend(model.estimators_)
            importances_list.append(model.feature_importances_)
            tree_count += n_trees
        
        # Create aggregated model
        BaseModel = RandomForestClassifier if self.model_type == "classifier" else RandomForestRegressor
        self.aggregated_model = BaseModel(n_estimators=len(all_trees), random_state=42)
        self.aggregated_model.estimators_ = np.array(all_trees)
        self.aggregated_model.n_features_in_ = self.n_features_
        
        # Weighted average feature importances
        self._compute_feature_importances(importances_list)
        
        return self.aggregated_model
    
    def _compute_feature_importances(self, importances_list: List[np.ndarray]):
        """Compute weighted average of feature importances."""
        weights = np.array([len(imp) for imp in importances_list])
        weights = weights / weights.sum()
        
        self.feature_importances_ = np.average(
            importances_list, 
            axis=0, 
            weights=weights
        )
        self.aggregated_model.feature_importances_ = self.feature_importances_
    
    def get_tenant_explanation(self, tenant_id: str) -> Dict:
        """Get explainability metrics for a specific tenant."""
        if tenant_id not in self.tenant_contributions:
            raise ValueError(f"Tenant {tenant_id} not found")
        
        tree_indices = self.tenant_contributions[tenant_id]
        contribution_ratio = len(tree_indices) / len(self.aggregated_model.estimators_)
        
        return {
            "tenant_id": tenant_id,
            "tree_indices": tree_indices,
            "num_trees": len(tree_indices),
            "contribution_ratio": contribution_ratio,
            "trees_out_of_total": f"{len(tree_indices)}/{len(self.aggregated_model.estimators_)}"
        }
    
    def predict(self, X, use_tenant_trees: str = None):
        """
        Predict using aggregated or tenant-specific trees.
        
        Args:
            X: Input features
            use_tenant_trees: Optional tenant_id to use only that tenant's trees
        """
        if use_tenant_trees and use_tenant_trees in self.tenant_contributions:
            indices = self.tenant_contributions[use_tenant_trees]
            trees = self.aggregated_model.estimators_[indices]
            return np.mean([tree.predict(X) for tree in trees], axis=0)
        
        return self.aggregated_model.predict(X)