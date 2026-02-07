"""
Demonstration of Explainable Tenant Selection in Federated Learning
"""

from orchestrator import Orchestrator, SelectionReason
from tenant_manager import TenantManager
import json


def print_section(title: str):
    """Print a formatted section header"""
    print(f"\n{'='*60}")
    print(f"{title:^60}")
    print(f"{'='*60}\n")


def demonstrate_explainable_selection():
    """Demonstrate explainable tenant selection features"""
    
    # Initialize managers
    tm = TenantManager()
    orchestrator = Orchestrator(tm, min_quorum=2, selection_log_dir="./selection_logs")
    
    # Create several tenants
    print_section("Creating Tenants")
    tenant_ids = []
    tenant_names = ["Hospital_A", "Hospital_B", "Hospital_C", "Hospital_D", "Hospital_E"]
    
    for name in tenant_names:
        tid = tm.create_tenant(name=name, owner=f"owner_{name}")
        tenant_ids.append(tid)
        print(f"✓ Created tenant: {name} (ID: {tid[:8]}...)")
    
    # Round 1: Initial selection with fairness
    print_section("Round 1: Initial Selection (Fairness)")
    round1_id = orchestrator.create_round(round_number=1, max_tenants=3)
    print(f"Round ID: {round1_id[:8]}...")
    
    # Display selection logs
    selection_logs = orchestrator.get_selection_logs_for_round(round1_id)
    print(f"\nSelection Decisions ({len(selection_logs)} tenants evaluated):")
    for log in selection_logs:
        status = "✓ SELECTED" if log.selected else "✗ SKIPPED"
        print(f"{status:15} | Tenant: {log.tenant_id[:8]}... | Reason: {log.reason.value:25} | Details: {log.metadata}")
    
    # Round 2: Rotation kicks in
    print_section("Round 2: Rotation-Based Selection")
    round2_id = orchestrator.create_round(round_number=2, max_tenants=3)
    print(f"Round ID: {round2_id[:8]}...")
    
    selection_logs = orchestrator.get_selection_logs_for_round(round2_id)
    print(f"\nSelection Decisions ({len(selection_logs)} tenants evaluated):")
    for log in selection_logs:
        status = "✓ SELECTED" if log.selected else "✗ SKIPPED"
        print(f"{status:15} | Tenant: {log.tenant_id[:8]}... | Reason: {log.reason.value:25} | Details: {log.metadata}")
    
    # Round 3: Continue rotation
    print_section("Round 3: Continued Rotation")
    round3_id = orchestrator.create_round(round_number=3, max_tenants=3)
    print(f"Round ID: {round3_id[:8]}...")
    
    selection_logs = orchestrator.get_selection_logs_for_round(round3_id)
    print(f"\nSelection Decisions ({len(selection_logs)} tenants evaluated):")
    for log in selection_logs:
        status = "✓ SELECTED" if log.selected else "✗ SKIPPED"
        print(f"{status:15} | Tenant: {log.tenant_id[:8]}... | Reason: {log.reason.value:25} | Details: {log.metadata}")
    
    # Display tenant-specific history
    print_section("Tenant Selection History")
    first_tenant = tenant_ids[0]
    history = orchestrator.get_tenant_selection_history(first_tenant)
    print(f"History for tenant {first_tenant[:8]}...:\n")
    for entry in history:
        status = "SELECTED" if entry["selected"] else "SKIPPED"
        print(f"  Round {entry['round_number']}: {status:10} - {entry['reason']:25} - {entry['metadata']}")
    
    # Display overall analytics
    print_section("Selection Analytics")
    analytics = orchestrator.get_selection_analytics()
    
    print(f"Total Rounds: {analytics['total_rounds']}")
    print(f"\nSelection Reason Distribution:")
    for reason, count in analytics['selection_reasons'].items():
        print(f"  {reason:30}: {count:3}")
    
    print(f"\nFairness Metrics:")
    if analytics['fairness_metrics']:
        for metric, value in analytics['fairness_metrics'].items():
            print(f"  {metric:25}: {value:.3f}")
    
    print(f"\nTenant Statistics:")
    for tenant_id, stats in list(analytics['tenant_statistics'].items())[:3]:
        print(f"\n  Tenant {tenant_id[:8]}...:")
        print(f"    Selected: {stats['selected_count']}/{stats['total_rounds']} rounds")
        print(f"    Selection Rate: {stats['selection_rate']:.2%}")
    
    # Show selection metadata structure
    print_section("Selection Metadata Structure")
    metadata = orchestrator.get_selection_metadata(round1_id)
    if metadata:
        print(f"Round Number: {metadata.round_number}")
        print(f"Total Tenants: {metadata.total_tenants}")
        print(f"Selected: {metadata.selected_count}")
        print(f"Skipped: {metadata.skipped_count}")
        print(f"Timestamp: {metadata.selection_timestamp}")
        print(f"Log Entries: {len(metadata.selection_logs)}")
    
    # Show persisted log file example
    print_section("Persisted Selection Logs")
    print("Selection logs are automatically saved to:")
    print(f"  ./selection_logs/round_<number>_<round_id>.json")
    print("\nEach log file contains:")
    print("  - Round metadata (ID, number, timestamp)")
    print("  - All tenant selection decisions")
    print("  - Reasons for each decision")
    print("  - Additional context metadata")
    print("\nThese logs enable:")
    print("  ✓ Audit trails for compliance")
    print("  ✓ Fairness analysis")
    print("  ✓ Debugging selection logic")
    print("  ✓ Historical analytics")


if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════╗
║   Federated Learning: Explainable Tenant Selection Demo     ║
╚══════════════════════════════════════════════════════════════╝
""")
    demonstrate_explainable_selection()
    print("\n" + "="*60)
    print("Demo completed successfully!".center(60))
    print("="*60 + "\n")
