"""
Quick test to verify all Model Registry API methods work correctly
"""

from model_registry import ModelRegistry
import json


def test_all_apis():
    """Test all API methods"""
    print("Testing Model Registry APIs...")
    
    # Initialize registry with test data
    registry = ModelRegistry(registry_path="./test_registry")
    
    # Register a few versions
    print("\n✓ Testing register_version()...")
    v1 = registry.register_version(
        round_number=1,
        participating_tenants=["t1", "t2"],
        loss=0.70,
        mae=0.50,
        loss_before=0.85,
        mae_before=0.62
    )
    assert v1 == "v1", "Version should be v1"
    
    v2 = registry.register_version(
        round_number=2,
        participating_tenants=["t3", "t4"],
        loss=0.60,
        mae=0.45,
        loss_before=0.70,
        mae_before=0.50
    )
    assert v2 == "v2", "Version should be v2"
    
    # Test get_performance_over_rounds
    print("✓ Testing get_performance_over_rounds()...")
    performance = registry.get_performance_over_rounds()
    assert len(performance) == 2, "Should have 2 rounds"
    assert performance[0]['round_number'] == 1
    assert 'loss_improvement_pct' in performance[0]
    assert performance[0]['loss_improvement_pct'] > 0  # Should be improvement
    
    # Test get_round_contribution_metadata
    print("✓ Testing get_round_contribution_metadata()...")
    contrib1 = registry.get_round_contribution_metadata(1)
    assert contrib1 is not None
    assert contrib1['round_number'] == 1
    assert contrib1['contributing_tenants'] == ["t1", "t2"]
    assert contrib1['tenant_count'] == 2
    assert contrib1['improvement_achieved'] == True
    
    # Test get_all_round_contributions
    print("✓ Testing get_all_round_contributions()...")
    all_contribs = registry.get_all_round_contributions()
    assert len(all_contribs) == 2
    assert all_contribs[0]['round_number'] == 1
    assert all_contribs[1]['round_number'] == 2
    
    # Test get_improvement_summary
    print("✓ Testing get_improvement_summary()...")
    summary = registry.get_improvement_summary()
    assert summary['total_rounds'] == 2
    assert summary['rounds_with_loss_improvement'] == 2
    assert summary['initial_loss'] == 0.85
    assert summary['final_loss'] == 0.60
    assert summary['total_loss_improvement_pct'] > 0
    
    # Test get_tenant_contribution_stats
    print("✓ Testing get_tenant_contribution_stats()...")
    tenant_stats = registry.get_tenant_contribution_stats()
    assert len(tenant_stats) == 4  # t1, t2, t3, t4
    assert 't1' in tenant_stats
    assert tenant_stats['t1']['rounds_contributed'] == 1
    assert tenant_stats['t1']['improvement_rate'] == 1.0
    
    # Test persisted files exist
    print("✓ Testing persistence...")
    from pathlib import Path
    assert Path("./test_registry/analytics.json").exists()
    assert Path("./test_registry/metadata.json").exists()
    
    # Verify analytics file content
    with open("./test_registry/analytics.json", 'r') as f:
        data = json.load(f)
        assert "round_metrics" in data
        assert "round_contributions" in data
        assert "1" in data["round_metrics"]
        assert "2" in data["round_metrics"]
    
    print("\n" + "="*50)
    print("✅ ALL TESTS PASSED!")
    print("="*50)
    print("\nVerified:")
    print("  ✓ register_version() with improvement tracking")
    print("  ✓ get_performance_over_rounds()")
    print("  ✓ get_round_contribution_metadata()")
    print("  ✓ get_all_round_contributions()")
    print("  ✓ get_improvement_summary()")
    print("  ✓ get_tenant_contribution_stats()")
    print("  ✓ Persistence (analytics.json + metadata.json)")
    print("  ✓ Delta calculations (absolute + percentage)")
    print("  ✓ Tenant associations")
    
    # Cleanup
    import shutil
    shutil.rmtree("./test_registry")
    print("\n✓ Cleanup completed")


if __name__ == "__main__":
    test_all_apis()
