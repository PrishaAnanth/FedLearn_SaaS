"""
Selection Analytics API for Federated Learning Orchestration

Provides analytics endpoints for querying and analyzing tenant selection logs
"""

from typing import Dict, List, Optional
from pathlib import Path
import json
from datetime import datetime
from dataclasses import dataclass


@dataclass
class SelectionSummary:
    """Summary statistics for tenant selection"""
    total_rounds: int
    total_selections: int
    total_skips: int
    selection_rate: float
    reasons_breakdown: Dict[str, int]


class SelectionAnalytics:
    """Analytics interface for tenant selection logs"""
    
    def __init__(self, log_dir: str = "./selection_logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
    
    def load_round_logs(self, round_number: int) -> Optional[Dict]:
        """Load selection logs for a specific round"""
        # Find log file for this round
        pattern = f"round_{round_number}_*.json"
        matching_files = list(self.log_dir.glob(pattern))
        
        if not matching_files:
            return None
        
        # Load the first matching file
        with open(matching_files[0], 'r') as f:
            return json.load(f)
    
    def load_all_logs(self) -> List[Dict]:
        """Load all selection logs"""
        logs = []
        for log_file in sorted(self.log_dir.glob("round_*.json")):
            with open(log_file, 'r') as f:
                logs.append(json.load(f))
        return logs
    
    def get_tenant_summary(self, tenant_id: str) -> SelectionSummary:
        """Get selection summary for a specific tenant"""
        all_logs = self.load_all_logs()
        
        total_rounds = 0
        total_selections = 0
        total_skips = 0
        reasons = {}
        
        for round_log in all_logs:
            for log_entry in round_log["selection_logs"]:
                if log_entry["tenant_id"] == tenant_id:
                    total_rounds += 1
                    reason = log_entry["reason"]
                    reasons[reason] = reasons.get(reason, 0) + 1
                    
                    if log_entry["selected"]:
                        total_selections += 1
                    else:
                        total_skips += 1
        
        selection_rate = total_selections / total_rounds if total_rounds > 0 else 0.0
        
        return SelectionSummary(
            total_rounds=total_rounds,
            total_selections=total_selections,
            total_skips=total_skips,
            selection_rate=selection_rate,
            reasons_breakdown=reasons
        )
    
    def get_fairness_report(self) -> Dict:
        """Generate fairness report across all tenants"""
        all_logs = self.load_all_logs()
        tenant_stats = {}
        
        # Collect stats for each tenant
        for round_log in all_logs:
            for log_entry in round_log["selection_logs"]:
                tenant_id = log_entry["tenant_id"]
                
                if tenant_id not in tenant_stats:
                    tenant_stats[tenant_id] = {
                        "rounds": 0,
                        "selected": 0,
                        "skipped": 0
                    }
                
                tenant_stats[tenant_id]["rounds"] += 1
                if log_entry["selected"]:
                    tenant_stats[tenant_id]["selected"] += 1
                else:
                    tenant_stats[tenant_id]["skipped"] += 1
        
        # Calculate metrics
        selection_rates = []
        for tid, stats in tenant_stats.items():
            rate = stats["selected"] / stats["rounds"] if stats["rounds"] > 0 else 0.0
            selection_rates.append(rate)
            stats["selection_rate"] = rate
        
        # Calculate fairness metrics
        if selection_rates:
            mean_rate = sum(selection_rates) / len(selection_rates)
            variance = sum((r - mean_rate) ** 2 for r in selection_rates) / len(selection_rates)
            std_dev = variance ** 0.5
            
            fairness_metrics = {
                "mean_selection_rate": mean_rate,
                "std_deviation": std_dev,
                "min_selection_rate": min(selection_rates),
                "max_selection_rate": max(selection_rates),
                "coefficient_of_variation": std_dev / mean_rate if mean_rate > 0 else 0.0
            }
        else:
            fairness_metrics = {}
        
        return {
            "tenant_statistics": tenant_stats,
            "fairness_metrics": fairness_metrics,
            "total_tenants": len(tenant_stats),
            "total_rounds": len(all_logs)
        }
    
    def get_selection_timeline(self) -> List[Dict]:
        """Get chronological timeline of selections"""
        all_logs = self.load_all_logs()
        timeline = []
        
        for round_log in all_logs:
            selected_tenants = [
                log["tenant_id"] 
                for log in round_log["selection_logs"] 
                if log["selected"]
            ]
            
            timeline.append({
                "round_number": round_log["round_number"],
                "round_id": round_log["round_id"],
                "timestamp": round_log["selection_timestamp"],
                "selected_count": round_log["selected_count"],
                "skipped_count": round_log["skipped_count"],
                "selected_tenants": selected_tenants
            })
        
        return sorted(timeline, key=lambda x: x["round_number"])
    
    def get_reason_distribution(self) -> Dict[str, int]:
        """Get distribution of selection reasons across all rounds"""
        all_logs = self.load_all_logs()
        reason_counts = {}
        
        for round_log in all_logs:
            for log_entry in round_log["selection_logs"]:
                reason = log_entry["reason"]
                reason_counts[reason] = reason_counts.get(reason, 0) + 1
        
        return reason_counts
    
    def export_analytics_report(self, output_file: str = "selection_analytics_report.json"):
        """Export comprehensive analytics report"""
        report = {
            "generated_at": datetime.now().isoformat(),
            "fairness_report": self.get_fairness_report(),
            "timeline": self.get_selection_timeline(),
            "reason_distribution": self.get_reason_distribution()
        }
        
        output_path = Path(output_file)
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        return str(output_path)
    
    def query_by_reason(self, reason: str) -> List[Dict]:
        """Query all selections/skips by specific reason"""
        all_logs = self.load_all_logs()
        results = []
        
        for round_log in all_logs:
            for log_entry in round_log["selection_logs"]:
                if log_entry["reason"] == reason:
                    results.append({
                        "round_number": round_log["round_number"],
                        "round_id": round_log["round_id"],
                        "tenant_id": log_entry["tenant_id"],
                        "selected": log_entry["selected"],
                        "timestamp": log_entry["timestamp"],
                        "metadata": log_entry["metadata"]
                    })
        
        return results
    
    def get_rotation_effectiveness(self) -> Dict:
        """Analyze how well tenant rotation is working"""
        timeline = self.get_selection_timeline()
        
        if len(timeline) < 2:
            return {"status": "insufficient_data", "rounds": len(timeline)}
        
        # Track consecutive participation
        tenant_streaks = {}
        max_streak = 0
        current_streaks = {}
        
        for round_data in timeline:
            selected = set(round_data["selected_tenants"])
            
            # Update streaks
            for tenant in selected:
                current_streaks[tenant] = current_streaks.get(tenant, 0) + 1
                max_streak = max(max_streak, current_streaks[tenant])
            
            # Reset streaks for non-selected
            for tenant in list(current_streaks.keys()):
                if tenant not in selected:
                    current_streaks[tenant] = 0
        
        # Calculate unique participation per round
        avg_unique_per_round = sum(
            len(r["selected_tenants"]) for r in timeline
        ) / len(timeline)
        
        return {
            "max_consecutive_rounds": max_streak,
            "avg_selected_per_round": avg_unique_per_round,
            "total_rounds_analyzed": len(timeline),
            "rotation_quality": "good" if max_streak <= 2 else "needs_improvement"
        }


def print_analytics_demo():
    """Demonstrate analytics capabilities"""
    analytics = SelectionAnalytics()
    
    print("="*60)
    print("SELECTION ANALYTICS DEMO".center(60))
    print("="*60)
    
    # Fairness report
    print("\n📊 Fairness Report:")
    fairness = analytics.get_fairness_report()
    if fairness.get("fairness_metrics"):
        print(f"  Mean Selection Rate: {fairness['fairness_metrics']['mean_selection_rate']:.2%}")
        print(f"  Std Deviation: {fairness['fairness_metrics']['std_deviation']:.4f}")
        print(f"  CV (lower is fairer): {fairness['fairness_metrics']['coefficient_of_variation']:.4f}")
    
    # Reason distribution
    print("\n📋 Reason Distribution:")
    reasons = analytics.get_reason_distribution()
    for reason, count in sorted(reasons.items(), key=lambda x: x[1], reverse=True):
        print(f"  {reason:30}: {count:3}")
    
    # Rotation effectiveness
    print("\n🔄 Rotation Effectiveness:")
    rotation = analytics.get_rotation_effectiveness()
    for key, value in rotation.items():
        print(f"  {key:30}: {value}")
    
    # Export report
    print("\n💾 Exporting comprehensive report...")
    report_path = analytics.export_analytics_report()
    print(f"  ✓ Report saved to: {report_path}")
    
    print("\n" + "="*60)


if __name__ == "__main__":
    print_analytics_demo()
