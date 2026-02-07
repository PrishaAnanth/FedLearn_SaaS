"""
Demonstration of Model Registry Improvement Analytics

Shows how to track model performance improvements over federated learning rounds
with before/after metrics, deltas, and tenant contribution tracking.
"""

from model_registry import ModelRegistry
import json


def print_section(title: str):
    """Print a formatted section header"""
    print(f"\n{'='*70}")
    print(f"{title:^70}")
    print(f"{'='*70}\n")


def simulate_federated_training():
    """Simulate federated learning rounds with improvement tracking"""
    
    # Initialize registry
    registry = ModelRegistry(registry_path="./model_registry")
    
    print_section("Federated Learning - Model Improvement Analytics")
    
    # Simulate initial baseline model
    print("📊 Initial Baseline Model:")
    initial_loss = 0.850
    initial_mae = 0.620
    print(f"   Loss: {initial_loss:.4f}")
    print(f"   MAE:  {initial_mae:.4f}")
    
    # Round 1: First training round
    print_section("Round 1: Training with 3 Tenants")
    tenants_r1 = ["hospital_a", "hospital_b", "hospital_c"]
    loss_after_r1 = 0.720
    mae_after_r1 = 0.540
    
    version_r1 = registry.register_version(
        round_number=1,
        participating_tenants=tenants_r1,
        loss=loss_after_r1,
        mae=mae_after_r1,
        loss_before=initial_loss,
        mae_before=initial_mae
    )
    
    print(f"Version: {version_r1}")
    print(f"Contributing Tenants: {', '.join(tenants_r1)}")
    print(f"\nMetrics:")
    print(f"  Loss: {initial_loss:.4f} → {loss_after_r1:.4f} (Δ {loss_after_r1 - initial_loss:+.4f})")
    print(f"  MAE:  {initial_mae:.4f} → {mae_after_r1:.4f} (Δ {mae_after_r1 - initial_mae:+.4f})")
    
    model_r1 = registry.get_version(version_r1)
    print(f"\n✅ Improvement:")
    print(f"  Loss: {model_r1.loss_improvement_pct:+.2f}%")
    print(f"  MAE:  {model_r1.mae_improvement_pct:+.2f}%")
    
    # Round 2: Different tenants
    print_section("Round 2: Training with Different Tenants")
    tenants_r2 = ["hospital_d", "hospital_e", "hospital_a"]
    loss_after_r2 = 0.650
    mae_after_r2 = 0.485
    
    version_r2 = registry.register_version(
        round_number=2,
        participating_tenants=tenants_r2,
        loss=loss_after_r2,
        mae=mae_after_r2,
        loss_before=loss_after_r1,
        mae_before=mae_after_r1
    )
    
    print(f"Version: {version_r2}")
    print(f"Contributing Tenants: {', '.join(tenants_r2)}")
    print(f"\nMetrics:")
    print(f"  Loss: {loss_after_r1:.4f} → {loss_after_r2:.4f} (Δ {loss_after_r2 - loss_after_r1:+.4f})")
    print(f"  MAE:  {mae_after_r1:.4f} → {mae_after_r2:.4f} (Δ {mae_after_r2 - mae_after_r1:+.4f})")
    
    model_r2 = registry.get_version(version_r2)
    print(f"\n✅ Improvement:")
    print(f"  Loss: {model_r2.loss_improvement_pct:+.2f}%")
    print(f"  MAE:  {model_r2.mae_improvement_pct:+.2f}%")
    
    # Round 3: More tenants
    print_section("Round 3: Training with Expanded Tenant Set")
    tenants_r3 = ["hospital_b", "hospital_c", "hospital_d", "hospital_f"]
    loss_after_r3 = 0.580
    mae_after_r3 = 0.430
    
    version_r3 = registry.register_version(
        round_number=3,
        participating_tenants=tenants_r3,
        loss=loss_after_r3,
        mae=mae_after_r3,
        loss_before=loss_after_r2,
        mae_before=mae_after_r2
    )
    
    print(f"Version: {version_r3}")
    print(f"Contributing Tenants: {', '.join(tenants_r3)}")
    print(f"\nMetrics:")
    print(f"  Loss: {loss_after_r2:.4f} → {loss_after_r3:.4f} (Δ {loss_after_r3 - loss_after_r2:+.4f})")
    print(f"  MAE:  {mae_after_r2:.4f} → {mae_after_r3:.4f} (Δ {mae_after_r3 - mae_after_r2:+.4f})")
    
    model_r3 = registry.get_version(version_r3)
    print(f"\n✅ Improvement:")
    print(f"  Loss: {model_r3.loss_improvement_pct:+.2f}%")
    print(f"  MAE:  {model_r3.mae_improvement_pct:+.2f}%")
    
    # Round 4: Slight degradation (for realism)
    print_section("Round 4: Training with New Tenants")
    tenants_r4 = ["hospital_g", "hospital_h"]
    loss_after_r4 = 0.595  # Slight increase
    mae_after_r4 = 0.420   # Small improvement
    
    version_r4 = registry.register_version(
        round_number=4,
        participating_tenants=tenants_r4,
        loss=loss_after_r4,
        mae=mae_after_r4,
        loss_before=loss_after_r3,
        mae_before=mae_after_r3
    )
    
    print(f"Version: {version_r4}")
    print(f"Contributing Tenants: {', '.join(tenants_r4)}")
    print(f"\nMetrics:")
    print(f"  Loss: {loss_after_r3:.4f} → {loss_after_r4:.4f} (Δ {loss_after_r4 - loss_after_r3:+.4f})")
    print(f"  MAE:  {mae_after_r3:.4f} → {mae_after_r4:.4f} (Δ {mae_after_r4 - mae_after_r3:+.4f})")
    
    model_r4 = registry.get_version(version_r4)
    print(f"\n⚠️  Mixed Results:")
    print(f"  Loss: {model_r4.loss_improvement_pct:+.2f}% (degraded)")
    print(f"  MAE:  {model_r4.mae_improvement_pct:+.2f}% (improved)")
    
    return registry


def demonstrate_analytics(registry: ModelRegistry):
    """Demonstrate analytics APIs"""
    
    # Performance over rounds
    print_section("API: get_performance_over_rounds()")
    performance = registry.get_performance_over_rounds()
    
    print(f"{'Round':<8} {'Version':<10} {'Loss':<10} {'MAE':<10} {'Loss Δ%':<12} {'MAE Δ%':<12}")
    print("-" * 70)
    for perf in performance:
        loss_pct = f"{perf.get('loss_improvement_pct', 0):+.2f}%" if perf.get('loss_improvement_pct') is not None else "N/A"
        mae_pct = f"{perf.get('mae_improvement_pct', 0):+.2f}%" if perf.get('mae_improvement_pct') is not None else "N/A"
        print(f"{perf['round_number']:<8} {perf['version']:<10} {perf['loss']:<10.4f} {perf['mae']:<10.4f} {loss_pct:<12} {mae_pct:<12}")
    
    # Round contribution metadata
    print_section("API: get_round_contribution_metadata()")
    for round_num in [1, 2, 3]:
        contrib = registry.get_round_contribution_metadata(round_num)
        if contrib:
            print(f"Round {round_num}:")
            print(f"  Tenants: {', '.join(contrib['contributing_tenants'])}")
            print(f"  Tenant Count: {contrib['tenant_count']}")
            print(f"  Improvement Achieved: {contrib['improvement_achieved']}")
            print(f"  Loss Δ: {contrib['metrics']['loss_delta']:+.4f} ({contrib['metrics']['loss_improvement_pct']:+.2f}%)")
            print(f"  MAE Δ:  {contrib['metrics']['mae_delta']:+.4f} ({contrib['metrics']['mae_improvement_pct']:+.2f}%)")
            print()
    
    # All round contributions
    print_section("API: get_all_round_contributions()")
    all_contributions = registry.get_all_round_contributions()
    print(f"Total rounds tracked: {len(all_contributions)}")
    print(f"\n{'Round':<8} {'Tenants':<10} {'Improved':<12} {'Loss Δ%':<12} {'MAE Δ%':<12}")
    print("-" * 70)
    for contrib in all_contributions:
        improved = "✓" if contrib['improvement_achieved'] else "✗"
        print(f"{contrib['round_number']:<8} {contrib['tenant_count']:<10} {improved:<12} "
              f"{contrib['metrics']['loss_improvement_pct']:+.2f}%{'':<7} "
              f"{contrib['metrics']['mae_improvement_pct']:+.2f}%")
    
    # Improvement summary
    print_section("API: get_improvement_summary()")
    summary = registry.get_improvement_summary()
    
    print(f"📈 Overall Performance:")
    print(f"  Total Rounds: {summary['total_rounds']}")
    print(f"  Rounds with Loss Improvement: {summary['rounds_with_loss_improvement']}/{summary['total_rounds']}")
    print(f"  Rounds with MAE Improvement: {summary['rounds_with_mae_improvement']}/{summary['total_rounds']}")
    print(f"  Loss Improvement Rate: {summary['loss_improvement_rate']:.1%}")
    print(f"  MAE Improvement Rate: {summary['mae_improvement_rate']:.1%}")
    
    print(f"\n📊 Average Per-Round Improvements:")
    print(f"  Loss: {summary['avg_loss_improvement_pct']:+.2f}%")
    print(f"  MAE:  {summary['avg_mae_improvement_pct']:+.2f}%")
    
    print(f"\n🎯 Total Progress:")
    print(f"  Initial Loss: {summary['initial_loss']:.4f} → Final: {summary['final_loss']:.4f}")
    print(f"  Initial MAE:  {summary['initial_mae']:.4f} → Final: {summary['final_mae']:.4f}")
    print(f"  Total Loss Improvement: {summary['total_loss_improvement_pct']:+.2f}%")
    print(f"  Total MAE Improvement:  {summary['total_mae_improvement_pct']:+.2f}%")
    
    # Tenant contribution stats
    print_section("API: get_tenant_contribution_stats()")
    tenant_stats = registry.get_tenant_contribution_stats()
    
    print(f"{'Tenant':<15} {'Rounds':<10} {'Improved':<12} {'Avg Loss Δ%':<15} {'Avg MAE Δ%':<15}")
    print("-" * 70)
    for tenant_id, stats in sorted(tenant_stats.items()):
        print(f"{tenant_id:<15} {stats['rounds_contributed']:<10} "
              f"{stats['rounds_with_improvement']}/{stats['rounds_contributed']}{'':<7} "
              f"{stats['avg_loss_improvement_pct']:+.2f}%{'':<10} "
              f"{stats['avg_mae_improvement_pct']:+.2f}%")
    
    # Show persisted analytics file
    print_section("Persisted Analytics")
    print("Analytics automatically saved to:")
    print("  📁 ./model_registry/analytics.json")
    print("  📁 ./model_registry/metadata.json")
    print("\nThese files contain:")
    print("  ✓ Round-by-round metrics with before/after values")
    print("  ✓ Improvement deltas and percentages")
    print("  ✓ Tenant contribution associations")
    print("  ✓ Complete audit trail for compliance")


def main():
    """Run the demonstration"""
    print("""
╔════════════════════════════════════════════════════════════════════╗
║      Model Registry: Improvement Analytics Demonstration          ║
╚════════════════════════════════════════════════════════════════════╝
""")
    
    # Simulate training
    registry = simulate_federated_training()
    
    # Demonstrate analytics
    demonstrate_analytics(registry)
    
    print("\n" + "="*70)
    print("Demo completed successfully!".center(70))
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
