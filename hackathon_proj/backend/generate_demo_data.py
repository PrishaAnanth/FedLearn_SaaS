"""
Generate sample federated learning data for visualization demo

Populates the model registry with realistic training data.
"""

import sys
import os

# Add parent directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'saas'))

from model_registry import ModelRegistry
import random


def generate_demo_data():
    """Generate sample federated learning rounds"""
    
    print("=" * 60)
    print("Generating Federated Learning Demo Data")
    print("=" * 60 + "\n")
    
    # Initialize registry
    registry = ModelRegistry(registry_path="./saas/model_registry")
    
    # Define tenants
    tenants = [
        "hospital_a", "hospital_b", "hospital_c", "hospital_d", "hospital_e",
        "hospital_f", "hospital_g", "hospital_h", "clinic_1", "clinic_2"
    ]
    
    # Initial baseline
    current_loss = 0.850
    current_mae = 0.620
    
    print(f"Initial Baseline:")
    print(f"  Loss: {current_loss:.4f}")
    print(f"  MAE:  {current_mae:.4f}\n")
    
    # Generate 10 rounds
    for round_num in range(1, 11):
        # Select random subset of tenants (2-5 tenants per round)
        num_participants = random.randint(2, 5)
        participating_tenants = random.sample(tenants, num_participants)
        
        # Store before metrics
        loss_before = current_loss
        mae_before = current_mae
        
        # Simulate improvement (mostly improves, occasionally degrades)
        if random.random() > 0.15:  # 85% chance of improvement
            loss_improvement = random.uniform(0.02, 0.08)
            mae_improvement = random.uniform(0.015, 0.06)
            current_loss -= loss_improvement
            current_mae -= mae_improvement
        else:  # 15% chance of slight degradation
            loss_degradation = random.uniform(0.01, 0.03)
            mae_degradation = random.uniform(0.005, 0.02)
            current_loss += loss_degradation
            current_mae += mae_degradation
        
        # Ensure metrics don't go negative or too high
        current_loss = max(0.10, min(current_loss, loss_before))
        current_mae = max(0.08, min(current_mae, mae_before))
        
        # Register version
        version = registry.register_version(
            round_number=round_num,
            participating_tenants=participating_tenants,
            loss=current_loss,
            mae=current_mae,
            loss_before=loss_before,
            mae_before=mae_before
        )
        
        # Calculate improvements
        loss_delta = current_loss - loss_before
        mae_delta = current_mae - mae_before
        loss_pct = ((loss_before - current_loss) / loss_before) * 100
        mae_pct = ((mae_before - current_mae) / mae_before) * 100
        
        status = "✓" if (loss_delta < 0 or mae_delta < 0) else "⚠"
        
        print(f"{status} Round {round_num} ({version}):")
        print(f"  Tenants: {', '.join(participating_tenants)}")
        print(f"  Loss: {loss_before:.4f} → {current_loss:.4f} (Δ {loss_delta:+.4f}, {loss_pct:+.2f}%)")
        print(f"  MAE:  {mae_before:.4f} → {current_mae:.4f} (Δ {mae_delta:+.4f}, {mae_pct:+.2f}%)")
        print()
    
    # Print summary
    summary = registry.get_improvement_summary()
    print("=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"Total Rounds: {summary['total_rounds']}")
    print(f"Loss Improvement Rate: {summary['loss_improvement_rate']:.1%}")
    print(f"MAE Improvement Rate: {summary['mae_improvement_rate']:.1%}")
    print(f"\nTotal Progress:")
    print(f"  Loss: {summary['initial_loss']:.4f} → {summary['final_loss']:.4f} ({summary['total_loss_improvement_pct']:+.2f}%)")
    print(f"  MAE:  {summary['initial_mae']:.4f} → {summary['final_mae']:.4f} ({summary['total_mae_improvement_pct']:+.2f}%)")
    
    tenant_stats = registry.get_tenant_contribution_stats()
    print(f"\nActive Tenants: {len(tenant_stats)}")
    
    print("\n" + "=" * 60)
    print("✓ Demo data generation complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("  1. Start the API server: python backend/api_server.py")
    print("  2. Open fl_analytics.html in your browser")
    print("  3. Watch the charts update automatically!")


if __name__ == "__main__":
    generate_demo_data()
