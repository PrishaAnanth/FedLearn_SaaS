from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import uuid
import json
from pathlib import Path
from tenant_manager import TenantManager

# filepath: c:\Users\Priyanga\OneDrive\Desktop\hackathon_proj\saas\orchestrator.py


class RoundState(Enum):
    """Federated learning round states"""
    CREATED = "created"
    TRAINING = "training"
    AGGREGATING = "aggregating"
    COMPLETED = "completed"
    FAILED = "failed"


class SelectionReason(Enum):
    """Reasons for tenant selection or skipping"""
    SELECTED_AVAILABLE = "selected_available"  # Selected: tenant is available
    SELECTED_FAIRNESS = "selected_fairness"  # Selected: for fairness/balance
    SELECTED_ROTATION = "selected_rotation"  # Selected: part of rotation policy
    SKIPPED_UNAVAILABLE = "skipped_unavailable"  # Skipped: tenant unavailable
    SKIPPED_FAIRNESS = "skipped_fairness"  # Skipped: fairness limit reached
    SKIPPED_ROTATION = "skipped_rotation"  # Skipped: recently participated
    SKIPPED_QUOTA = "skipped_quota"  # Skipped: round quota filled


class SelectionReason(Enum):
    """Reasons for tenant selection or skipping"""
    SELECTED_AVAILABLE = "selected_available"  # Selected: tenant is available
    SELECTED_FAIRNESS = "selected_fairness"  # Selected: for fairness/balance
    SELECTED_ROTATION = "selected_rotation"  # Selected: part of rotation policy
    SKIPPED_UNAVAILABLE = "skipped_unavailable"  # Skipped: tenant unavailable
    SKIPPED_FAIRNESS = "skipped_fairness"  # Skipped: fairness limit reached
    SKIPPED_ROTATION = "skipped_rotation"  # Skipped: recently participated
    SKIPPED_QUOTA = "skipped_quota"  # Skipped: round quota filled


@dataclass
class TenantSelectionLog:
    """Log entry for tenant selection decision"""
    tenant_id: str
    selected: bool
    reason: SelectionReason
    timestamp: datetime
    metadata: Dict = field(default_factory=dict)  # Additional context


@dataclass
class RoundSelectionMetadata:
    """Selection metadata for a complete round"""
    round_id: str
    round_number: int
    selection_logs: List[TenantSelectionLog]
    total_tenants: int
    selected_count: int
    skipped_count: int
    selection_timestamp: datetime


@dataclass
class RoundParticipant:
    """Tenant participation in a round"""
    tenant_id: str
    training_client_id: str
    status: str = "pending"  # pending, training, completed, failed
    model_update_id: Optional[str] = None


@dataclass
class FLRound:
    """Federated learning round"""
    round_id: str
    round_number: int
    state: RoundState
    created_at: datetime
    participants: List[RoundParticipant] = field(default_factory=list)
    quorum: int = 2
    completed_at: Optional[datetime] = None
    selection_metadata: Optional[RoundSelectionMetadata] = None


class Orchestrator:
    """Orchestrate federated learning rounds with tenant isolation"""
    
    def __init__(self, tenant_manager: TenantManager, min_quorum: int = 2, 
                 selection_log_dir: str = "./selection_logs"):
        self.tenant_manager = tenant_manager
        self.min_quorum = min_quorum
        self._rounds: Dict[str, FLRound] = {}
        self._current_round: Optional[FLRound] = None
        self._selection_metadata: Dict[str, RoundSelectionMetadata] = {}
        self._tenant_participation_history: Dict[str, List[int]] = {}  # tenant_id -> round_numbers
        self._selection_log_dir = Path(selection_log_dir)
        self._selection_log_dir.mkdir(parents=True, exist_ok=True)
    
    def create_round(self, round_number: int, tenant_subset: Optional[List[str]] = None,
                    max_tenants: Optional[int] = None) -> str:
        """Create new FL round with selected tenants and explainable selection"""
        round_id = str(uuid.uuid4())
        
        # Select tenants with explainable selection if not provided
        if tenant_subset is None:
            selection_result = self._select_tenant_subset_with_logging(
                round_number=round_number,
                max_tenants=max_tenants
            )
            tenant_subset = selection_result["selected_tenants"]
            selection_metadata = selection_result["metadata"]
        else:
            # Manual selection - create basic metadata
            selection_metadata = self._create_manual_selection_metadata(
                round_id, round_number, tenant_subset
            )
        
        # Enforce quorum
        if len(tenant_subset) < self.min_quorum:
            raise ValueError(f"Insufficient tenants: {len(tenant_subset)} < {self.min_quorum}")
        
        # Create participants with strict isolation
        participants = []
        for tenant_id in tenant_subset:
            training_client = self.tenant_manager.get_training_client(tenant_id)
            participants.append(RoundParticipant(
                tenant_id=tenant_id,
                training_client_id=training_client
            ))
        
        # Update selection metadata with round_id
        selection_metadata.round_id = round_id
        
        # Create round
        fl_round = FLRound(
            round_id=round_id,
            round_number=round_number,
            state=RoundState.CREATED,
            created_at=datetime.now(),
            participants=participants,
            quorum=len(tenant_subset),
            selection_metadata=selection_metadata
        )
        
        self._rounds[round_id] = fl_round
        self._current_round = fl_round
        self._selection_metadata[round_id] = selection_metadata
        
        # Update participation history
        for tenant_id in tenant_subset:
            if tenant_id not in self._tenant_participation_history:
                self._tenant_participation_history[tenant_id] = []
            self._tenant_participation_history[tenant_id].append(round_number)
        
        # Persist selection metadata
        self._persist_selection_metadata(round_id, selection_metadata)
        
        return round_id
    
    def start_training(self, round_id: str) -> None:
        """Transition round to TRAINING state"""
        fl_round = self._get_round(round_id)
        if fl_round.state != RoundState.CREATED:
            raise ValueError(f"Cannot start training from state {fl_round.state}")
        
        fl_round.state = RoundState.TRAINING
        for participant in fl_round.participants:
            participant.status = "training"
    
    def submit_model_update(self, round_id: str, tenant_id: str, update_id: str) -> None:
        """Submit model update from tenant (no raw data)"""
        fl_round = self._get_round(round_id)
        
        if fl_round.state != RoundState.TRAINING:
            raise ValueError(f"Round not in training state: {fl_round.state}")
        
        # Find and update participant
        participant = next(
            (p for p in fl_round.participants if p.tenant_id == tenant_id),
            None
        )
        if not participant:
            raise ValueError(f"Tenant {tenant_id} not in round {round_id}")
        
        # Record update with tenant isolation
        participant.model_update_id = update_id
        participant.status = "completed"
        self.tenant_manager.add_model_update(tenant_id, update_id)
    
    def start_aggregation(self, round_id: str) -> None:
        """Transition round to AGGREGATING state when sufficient updates received"""
        fl_round = self._get_round(round_id)
        
        completed_count = sum(
            1 for p in fl_round.participants if p.status == "completed"
        )
        
        if completed_count < fl_round.quorum:
            raise ValueError(
                f"Insufficient updates: {completed_count} < {fl_round.quorum}"
            )
        
        fl_round.state = RoundState.AGGREGATING
    
    def complete_round(self, round_id: str, aggregated_model_id: str) -> None:
        """Complete round after aggregation"""
        fl_round = self._get_round(round_id)
        
        if fl_round.state != RoundState.AGGREGATING:
            raise ValueError(f"Round not in aggregating state: {fl_round.state}")
        
        fl_round.state = RoundState.COMPLETED
        fl_round.completed_at = datetime.now()
    
    def get_round_status(self, round_id: str) -> Dict:
        """Get round status without exposing raw data"""
        fl_round = self._get_round(round_id)
        
        return {
            "round_id": fl_round.round_id,
            "round_number": fl_round.round_number,
            "state": fl_round.state.value,
            "participant_count": len(fl_round.participants),
            "completed_updates": sum(
                1 for p in fl_round.participants if p.status == "completed"
            ),
            "quorum": fl_round.quorum,
            "created_at": fl_round.created_at.isoformat(),
            "completed_at": fl_round.completed_at.isoformat() if fl_round.completed_at else None
        }
    
    def _select_tenant_subset_with_logging(self, round_number: int, 
                                           max_tenants: Optional[int] = None) -> Dict:
        """Select tenants with explainable selection logic and logging"""
        active_tenants = self.tenant_manager.list_tenants()
        all_tenant_ids = [t.tenant_id for t in active_tenants]
        
        if not all_tenant_ids:
            raise ValueError("No active tenants available")
        
        selection_logs = []
        selected_tenants = []
        timestamp = datetime.now()
        
        # Determine max participants
        if max_tenants is None:
            max_tenants = len(all_tenant_ids)
        
        # Calculate participation scores for fairness
        participation_counts = {
            tid: len(self._tenant_participation_history.get(tid, []))
            for tid in all_tenant_ids
        }
        
        # Calculate recency scores (rounds since last participation)
        recency_scores = {}
        for tid in all_tenant_ids:
            history = self._tenant_participation_history.get(tid, [])
            if not history:
                recency_scores[tid] = float('inf')  # Never participated
            else:
                recency_scores[tid] = round_number - max(history)
        
        # Sort tenants by fairness (least participated first) and recency
        sorted_tenants = sorted(
            all_tenant_ids,
            key=lambda tid: (-recency_scores[tid], participation_counts[tid])
        )
        
        # Select tenants with explainable reasons
        for tenant_id in sorted_tenants:
            if len(selected_tenants) >= max_tenants:
                # Quota filled
                selection_logs.append(TenantSelectionLog(
                    tenant_id=tenant_id,
                    selected=False,
                    reason=SelectionReason.SKIPPED_QUOTA,
                    timestamp=timestamp,
                    metadata={
                        "quota_filled": len(selected_tenants),
                        "max_tenants": max_tenants
                    }
                ))
            else:
                # Select tenant - determine primary reason
                participation_count = participation_counts[tenant_id]
                recency = recency_scores[tenant_id]
                
                if recency == float('inf'):
                    reason = SelectionReason.SELECTED_ROTATION
                    metadata = {"reason_detail": "never_participated", "recency": "inf"}
                elif recency >= 2:  # Haven't participated in last 2 rounds
                    reason = SelectionReason.SELECTED_ROTATION
                    metadata = {"recency": recency, "participation_count": participation_count}
                elif participation_count <= min(participation_counts.values()):
                    reason = SelectionReason.SELECTED_FAIRNESS
                    metadata = {"participation_count": participation_count, "recency": recency}
                else:
                    reason = SelectionReason.SELECTED_AVAILABLE
                    metadata = {"participation_count": participation_count, "recency": recency}
                
                selected_tenants.append(tenant_id)
                selection_logs.append(TenantSelectionLog(
                    tenant_id=tenant_id,
                    selected=True,
                    reason=reason,
                    timestamp=timestamp,
                    metadata=metadata
                ))
        
        # Create selection metadata
        metadata = RoundSelectionMetadata(
            round_id="",  # Will be set in create_round
            round_number=round_number,
            selection_logs=selection_logs,
            total_tenants=len(all_tenant_ids),
            selected_count=len(selected_tenants),
            skipped_count=len(all_tenant_ids) - len(selected_tenants),
            selection_timestamp=timestamp
        )
        
        return {
            "selected_tenants": selected_tenants,
            "metadata": metadata
        }
    
    def _create_manual_selection_metadata(self, round_id: str, round_number: int,
                                         tenant_subset: List[str]) -> RoundSelectionMetadata:
        """Create metadata for manually specified tenant selection"""
        timestamp = datetime.now()
        all_tenants = [t.tenant_id for t in self.tenant_manager.list_tenants()]
        
        selection_logs = []
        for tenant_id in all_tenants:
            if tenant_id in tenant_subset:
                selection_logs.append(TenantSelectionLog(
                    tenant_id=tenant_id,
                    selected=True,
                    reason=SelectionReason.SELECTED_AVAILABLE,
                    timestamp=timestamp,
                    metadata={"selection_type": "manual"}
                ))
            else:
                selection_logs.append(TenantSelectionLog(
                    tenant_id=tenant_id,
                    selected=False,
                    reason=SelectionReason.SKIPPED_QUOTA,
                    timestamp=timestamp,
                    metadata={"selection_type": "manual"}
                ))
        
        return RoundSelectionMetadata(
            round_id=round_id,
            round_number=round_number,
            selection_logs=selection_logs,
            total_tenants=len(all_tenants),
            selected_count=len(tenant_subset),
            skipped_count=len(all_tenants) - len(tenant_subset),
            selection_timestamp=timestamp
        )
    
    def _persist_selection_metadata(self, round_id: str, 
                                   metadata: RoundSelectionMetadata) -> None:
        """Persist selection metadata to disk for analytics"""
        log_file = self._selection_log_dir / f"round_{metadata.round_number}_{round_id}.json"
        
        # Convert to serializable format
        log_data = {
            "round_id": metadata.round_id,
            "round_number": metadata.round_number,
            "selection_timestamp": metadata.selection_timestamp.isoformat(),
            "total_tenants": metadata.total_tenants,
            "selected_count": metadata.selected_count,
            "skipped_count": metadata.skipped_count,
            "selection_logs": [
                {
                    "tenant_id": log.tenant_id,
                    "selected": log.selected,
                    "reason": log.reason.value,
                    "timestamp": log.timestamp.isoformat(),
                    "metadata": log.metadata
                }
                for log in metadata.selection_logs
            ]
        }
        
        with open(log_file, 'w') as f:
            json.dump(log_data, f, indent=2)
    
    def get_selection_metadata(self, round_id: str) -> Optional[RoundSelectionMetadata]:
        """Get selection metadata for a specific round"""
        return self._selection_metadata.get(round_id)
    
    def get_selection_logs_for_round(self, round_id: str) -> List[TenantSelectionLog]:
        """Get selection logs for a specific round"""
        metadata = self._selection_metadata.get(round_id)
        return metadata.selection_logs if metadata else []
    
    def get_tenant_selection_history(self, tenant_id: str) -> List[Dict]:
        """Get selection history for a specific tenant across all rounds"""
        history = []
        for round_id, metadata in self._selection_metadata.items():
            for log in metadata.selection_logs:
                if log.tenant_id == tenant_id:
                    history.append({
                        "round_id": round_id,
                        "round_number": metadata.round_number,
                        "selected": log.selected,
                        "reason": log.reason.value,
                        "timestamp": log.timestamp.isoformat(),
                        "metadata": log.metadata
                    })
        return sorted(history, key=lambda x: x["round_number"])
    
    def get_selection_analytics(self) -> Dict:
        """Get analytics on tenant selection across all rounds"""
        analytics = {
            "total_rounds": len(self._selection_metadata),
            "selection_reasons": {},
            "tenant_statistics": {},
            "fairness_metrics": {}
        }
        
        # Count selection reasons
        reason_counts = {}
        tenant_stats = {}
        
        for metadata in self._selection_metadata.values():
            for log in metadata.selection_logs:
                # Count reasons
                reason = log.reason.value
                reason_counts[reason] = reason_counts.get(reason, 0) + 1
                
                # Track tenant stats
                if log.tenant_id not in tenant_stats:
                    tenant_stats[log.tenant_id] = {
                        "total_rounds": 0,
                        "selected_count": 0,
                        "skipped_count": 0,
                        "selection_rate": 0.0
                    }
                
                tenant_stats[log.tenant_id]["total_rounds"] += 1
                if log.selected:
                    tenant_stats[log.tenant_id]["selected_count"] += 1
                else:
                    tenant_stats[log.tenant_id]["skipped_count"] += 1
        
        # Calculate selection rates
        for tenant_id, stats in tenant_stats.items():
            if stats["total_rounds"] > 0:
                stats["selection_rate"] = stats["selected_count"] / stats["total_rounds"]
        
        # Fairness metrics
        if tenant_stats:
            selection_rates = [s["selection_rate"] for s in tenant_stats.values()]
            analytics["fairness_metrics"] = {
                "mean_selection_rate": sum(selection_rates) / len(selection_rates),
                "max_selection_rate": max(selection_rates),
                "min_selection_rate": min(selection_rates),
                "std_dev": self._calculate_std_dev(selection_rates)
            }
        
        analytics["selection_reasons"] = reason_counts
        analytics["tenant_statistics"] = tenant_stats
        
        return analytics
    
    def _calculate_std_dev(self, values: List[float]) -> float:
        """Calculate standard deviation"""
        if not values:
            return 0.0
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        return variance ** 0.5
    
    def _get_round(self, round_id: str) -> FLRound:
        """Retrieve round with validation"""
        if round_id not in self._rounds:
            raise ValueError(f"Round {round_id} not found")
        return self._rounds[round_id]