from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Optional
import json
from pathlib import Path


@dataclass
class RoundMetrics:
    """Metrics before and after a federated learning round"""
    round_number: int
    loss_before: float
    loss_after: float
    mae_before: float
    mae_after: float
    loss_delta: float  # Negative = improvement
    mae_delta: float   # Negative = improvement
    loss_improvement_pct: float  # Positive = improvement
    mae_improvement_pct: float   # Positive = improvement
    
    def to_dict(self) -> Dict:
        return {
            "round_number": self.round_number,
            "loss_before": self.loss_before,
            "loss_after": self.loss_after,
            "mae_before": self.mae_before,
            "mae_after": self.mae_after,
            "loss_delta": self.loss_delta,
            "mae_delta": self.mae_delta,
            "loss_improvement_pct": self.loss_improvement_pct,
            "mae_improvement_pct": self.mae_improvement_pct
        }


@dataclass
class RoundContribution:
    """Tenant contribution metadata for a round"""
    round_number: int
    contributing_tenants: List[str]
    tenant_count: int
    round_timestamp: datetime
    improvement_achieved: bool
    metrics: RoundMetrics
    
    def to_dict(self) -> Dict:
        return {
            "round_number": self.round_number,
            "contributing_tenants": self.contributing_tenants,
            "tenant_count": self.tenant_count,
            "round_timestamp": self.round_timestamp.isoformat(),
            "improvement_achieved": self.improvement_achieved,
            "metrics": self.metrics.to_dict()
        }


@dataclass
class ModelVersion:
    version: str
    round_number: int
    participating_tenants: List[str]
    timestamp: datetime
    loss: float
    mae: float
    # New fields for improvement tracking
    loss_before: Optional[float] = None
    mae_before: Optional[float] = None
    loss_delta: Optional[float] = None
    mae_delta: Optional[float] = None
    loss_improvement_pct: Optional[float] = None
    mae_improvement_pct: Optional[float] = None
    
    def to_dict(self) -> Dict:
        return {
            "version": self.version,
            "round_number": self.round_number,
            "participating_tenants": self.participating_tenants,
            "timestamp": self.timestamp.isoformat(),
            "loss": self.loss,
            "mae": self.mae,
            "loss_before": self.loss_before,
            "mae_before": self.mae_before,
            "loss_delta": self.loss_delta,
            "mae_delta": self.mae_delta,
            "loss_improvement_pct": self.loss_improvement_pct,
            "mae_improvement_pct": self.mae_improvement_pct
        }


class ModelRegistry:
    def __init__(self, registry_path: str = "./model_registry"):
        self.registry_path = Path(registry_path)
        self.registry_path.mkdir(exist_ok=True)
        self.metadata_file = self.registry_path / "metadata.json"
        self.analytics_file = self.registry_path / "analytics.json"
        self.versions: Dict[str, ModelVersion] = {}
        self.round_metrics: Dict[int, RoundMetrics] = {}
        self.round_contributions: Dict[int, RoundContribution] = {}
        self._load_metadata()
        self._load_analytics()
    
    def _load_metadata(self):
        """Load existing metadata from file."""
        if self.metadata_file.exists():
            with open(self.metadata_file, 'r') as f:
                data = json.load(f)
                for version_str, metadata in data.items():
                    metadata["timestamp"] = datetime.fromisoformat(metadata["timestamp"])
                    self.versions[version_str] = ModelVersion(**metadata)
    
    def _save_metadata(self):
        """Save metadata to file."""
        data = {v: version.to_dict() for v, version in self.versions.items()}
        with open(self.metadata_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def _load_analytics(self):
        """Load analytics data from file."""
        if self.analytics_file.exists():
            with open(self.analytics_file, 'r') as f:
                data = json.load(f)
                
                # Load round metrics
                if "round_metrics" in data:
                    for round_num_str, metrics_dict in data["round_metrics"].items():
                        self.round_metrics[int(round_num_str)] = RoundMetrics(**metrics_dict)
                
                # Load round contributions
                if "round_contributions" in data:
                    for round_num_str, contrib_dict in data["round_contributions"].items():
                        contrib_dict["round_timestamp"] = datetime.fromisoformat(contrib_dict["round_timestamp"])
                        contrib_dict["metrics"] = RoundMetrics(**contrib_dict["metrics"])
                        self.round_contributions[int(round_num_str)] = RoundContribution(**contrib_dict)
    
    def _save_analytics(self):
        """Save analytics data to file."""
        data = {
            "round_metrics": {
                str(rnd): metrics.to_dict() 
                for rnd, metrics in self.round_metrics.items()
            },
            "round_contributions": {
                str(rnd): contrib.to_dict() 
                for rnd, contrib in self.round_contributions.items()
            }
        }
        with open(self.analytics_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def register_version(
        self,
        round_number: int,
        participating_tenants: List[str],
        loss: float,
        mae: float,
        loss_before: Optional[float] = None,
        mae_before: Optional[float] = None
    ) -> str:
        """Register a new model version with improvement tracking."""
        version_num = len(self.versions) + 1
        version = f"v{version_num}"
        
        # Calculate deltas if before metrics provided
        loss_delta = None
        mae_delta = None
        loss_improvement_pct = None
        mae_improvement_pct = None
        
        if loss_before is not None and mae_before is not None:
            loss_delta = loss - loss_before  # Negative = improvement
            mae_delta = mae - mae_before     # Negative = improvement
            
            # Calculate percentage improvement (positive = improvement)
            if loss_before != 0:
                loss_improvement_pct = ((loss_before - loss) / loss_before) * 100
            if mae_before != 0:
                mae_improvement_pct = ((mae_before - mae) / mae_before) * 100
            
            # Store round metrics
            round_metrics = RoundMetrics(
                round_number=round_number,
                loss_before=loss_before,
                loss_after=loss,
                mae_before=mae_before,
                mae_after=mae,
                loss_delta=loss_delta,
                mae_delta=mae_delta,
                loss_improvement_pct=loss_improvement_pct,
                mae_improvement_pct=mae_improvement_pct
            )
            self.round_metrics[round_number] = round_metrics
            
            # Store round contribution
            improvement_achieved = (loss_delta < 0) or (mae_delta < 0)
            round_contribution = RoundContribution(
                round_number=round_number,
                contributing_tenants=participating_tenants.copy(),
                tenant_count=len(participating_tenants),
                round_timestamp=datetime.now(),
                improvement_achieved=improvement_achieved,
                metrics=round_metrics
            )
            self.round_contributions[round_number] = round_contribution
            
            # Save analytics
            self._save_analytics()
        
        model_version = ModelVersion(
            version=version,
            round_number=round_number,
            participating_tenants=participating_tenants,
            timestamp=datetime.now(),
            loss=loss,
            mae=mae,
            loss_before=loss_before,
            mae_before=mae_before,
            loss_delta=loss_delta,
            mae_delta=mae_delta,
            loss_improvement_pct=loss_improvement_pct,
            mae_improvement_pct=mae_improvement_pct
        )
        
        self.versions[version] = model_version
        self._save_metadata()
        return version
    
    def get_latest_model(self) -> Optional[ModelVersion]:
        """Get the latest model version."""
        if not self.versions:
            return None
        return max(self.versions.values(), key=lambda v: v.round_number)
    
    def list_model_versions(self) -> List[ModelVersion]:
        """List all model versions sorted by round number."""
        return sorted(self.versions.values(), key=lambda v: v.round_number)
    
    def get_version(self, version: str) -> Optional[ModelVersion]:
        """Get a specific model version."""
        return self.versions.get(version)
    
    def get_performance_over_rounds(self) -> List[Dict]:
        """
        Get model performance metrics across all rounds.
        
        Returns list of dicts with round number, loss, mae, and improvements.
        """
        performance = []
        
        for version in sorted(self.versions.values(), key=lambda v: v.round_number):
            round_data = {
                "round_number": version.round_number,
                "version": version.version,
                "loss": version.loss,
                "mae": version.mae,
                "timestamp": version.timestamp.isoformat()
            }
            
            # Add improvement metrics if available
            if version.loss_before is not None:
                round_data.update({
                    "loss_before": version.loss_before,
                    "mae_before": version.mae_before,
                    "loss_delta": version.loss_delta,
                    "mae_delta": version.mae_delta,
                    "loss_improvement_pct": version.loss_improvement_pct,
                    "mae_improvement_pct": version.mae_improvement_pct
                })
            
            performance.append(round_data)
        
        return performance
    
    def get_round_contribution_metadata(self, round_number: int) -> Optional[Dict]:
        """
        Get contribution metadata for a specific round.
        
        Returns dict with contributing tenants and improvement metrics.
        """
        if round_number not in self.round_contributions:
            return None
        
        contribution = self.round_contributions[round_number]
        return contribution.to_dict()
    
    def get_all_round_contributions(self) -> List[Dict]:
        """
        Get contribution metadata for all rounds.
        
        Returns list of dicts with tenant contributions and improvements.
        """
        return [
            contrib.to_dict() 
            for contrib in sorted(
                self.round_contributions.values(), 
                key=lambda c: c.round_number
            )
        ]
    
    def get_improvement_summary(self) -> Dict:
        """
        Get summary of improvements across all rounds.
        
        Returns aggregate statistics on model improvements.
        """
        if not self.round_metrics:
            return {
                "total_rounds": 0,
                "rounds_with_improvement": 0,
                "improvement_rate": 0.0
            }
        
        rounds_with_loss_improvement = sum(
            1 for m in self.round_metrics.values() if m.loss_delta < 0
        )
        rounds_with_mae_improvement = sum(
            1 for m in self.round_metrics.values() if m.mae_delta < 0
        )
        
        total_rounds = len(self.round_metrics)
        
        # Calculate average improvements
        avg_loss_improvement = sum(
            m.loss_improvement_pct for m in self.round_metrics.values()
        ) / total_rounds if total_rounds > 0 else 0.0
        
        avg_mae_improvement = sum(
            m.mae_improvement_pct for m in self.round_metrics.values()
        ) / total_rounds if total_rounds > 0 else 0.0
        
        # Get initial and final metrics
        first_round = min(self.round_metrics.keys())
        last_round = max(self.round_metrics.keys())
        
        initial_loss = self.round_metrics[first_round].loss_before
        final_loss = self.round_metrics[last_round].loss_after
        initial_mae = self.round_metrics[first_round].mae_before
        final_mae = self.round_metrics[last_round].mae_after
        
        total_loss_improvement = ((initial_loss - final_loss) / initial_loss * 100) if initial_loss != 0 else 0.0
        total_mae_improvement = ((initial_mae - final_mae) / initial_mae * 100) if initial_mae != 0 else 0.0
        
        return {
            "total_rounds": total_rounds,
            "rounds_with_loss_improvement": rounds_with_loss_improvement,
            "rounds_with_mae_improvement": rounds_with_mae_improvement,
            "loss_improvement_rate": rounds_with_loss_improvement / total_rounds,
            "mae_improvement_rate": rounds_with_mae_improvement / total_rounds,
            "avg_loss_improvement_pct": avg_loss_improvement,
            "avg_mae_improvement_pct": avg_mae_improvement,
            "total_loss_improvement_pct": total_loss_improvement,
            "total_mae_improvement_pct": total_mae_improvement,
            "initial_loss": initial_loss,
            "final_loss": final_loss,
            "initial_mae": initial_mae,
            "final_mae": final_mae
        }
    
    def get_tenant_contribution_stats(self) -> Dict[str, Dict]:
        """
        Get statistics on tenant contributions across all rounds.
        
        Returns dict mapping tenant_id to contribution statistics.
        """
        tenant_stats = {}
        
        for contribution in self.round_contributions.values():
            for tenant_id in contribution.contributing_tenants:
                if tenant_id not in tenant_stats:
                    tenant_stats[tenant_id] = {
                        "rounds_contributed": 0,
                        "rounds_with_improvement": 0,
                        "total_loss_delta": 0.0,
                        "total_mae_delta": 0.0,
                        "avg_loss_improvement_pct": 0.0,
                        "avg_mae_improvement_pct": 0.0
                    }
                
                stats = tenant_stats[tenant_id]
                stats["rounds_contributed"] += 1
                
                if contribution.improvement_achieved:
                    stats["rounds_with_improvement"] += 1
                
                stats["total_loss_delta"] += contribution.metrics.loss_delta
                stats["total_mae_delta"] += contribution.metrics.mae_delta
        
        # Calculate averages
        for tenant_id, stats in tenant_stats.items():
            rounds = stats["rounds_contributed"]
            if rounds > 0:
                stats["improvement_rate"] = stats["rounds_with_improvement"] / rounds
                
                # Collect improvement percentages for this tenant
                loss_improvements = []
                mae_improvements = []
                for contribution in self.round_contributions.values():
                    if tenant_id in contribution.contributing_tenants:
                        loss_improvements.append(contribution.metrics.loss_improvement_pct)
                        mae_improvements.append(contribution.metrics.mae_improvement_pct)
                
                stats["avg_loss_improvement_pct"] = sum(loss_improvements) / len(loss_improvements)
                stats["avg_mae_improvement_pct"] = sum(mae_improvements) / len(mae_improvements)
        
        return tenant_stats
