#!/usr/bin/env python3
import sys
sys.path.insert(0, r'c:\Users\Priyanga\OneDrive\Desktop\hackathon_proj')

from saas.model_registry import ModelRegistry

# Test the registry
registry = ModelRegistry(registry_path="./saas/model_registry")
print("Registry initialized successfully")
print(f"Versions: {len(registry.versions)}")
print(f"Round contributions: {len(registry.round_contributions)}")
print(f"Round metrics: {len(registry.round_metrics)}")

# Try calling the methods
try:
    performance = registry.get_performance_over_rounds()
    print(f"Performance: {performance}")
except Exception as e:
    print(f"Error in get_performance_over_rounds: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()

try:
    stats = registry.get_tenant_contribution_stats()
    print(f"Tenant stats: {stats}")
except Exception as e:
    print(f"Error in get_tenant_contribution_stats: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
