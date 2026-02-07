# Model Registry: Improvement Analytics

## Overview

The enhanced Model Registry provides comprehensive **improvement analytics** for federated learning, tracking model performance improvements across rounds with before/after metrics, deltas, and tenant contribution metadata.

## ✅ Requirements Fulfilled

### 1. Store MAE/Loss Before and After Each Round
- ✅ `RoundMetrics` dataclass stores both before and after values
- ✅ Automatic calculation and storage during model registration
- ✅ Persistent storage in `analytics.json`

### 2. Calculate Improvement Delta
- ✅ **Absolute delta**: `loss_delta`, `mae_delta` (negative = improvement)
- ✅ **Percentage improvement**: `loss_improvement_pct`, `mae_improvement_pct` (positive = improvement)
- ✅ Automatic calculation for each round

### 3. Associate Contributing Tenants with Each Round
- ✅ `RoundContribution` dataclass links tenants to rounds
- ✅ Tracks tenant count and improvement achievement
- ✅ Full audit trail of which tenants contributed to each round

### 4. Provide APIs to Fetch Performance and Contribution Data
- ✅ `get_performance_over_rounds()`: Complete performance timeline
- ✅ `get_round_contribution_metadata()`: Per-round contribution details
- ✅ `get_all_round_contributions()`: All rounds contribution data
- ✅ `get_improvement_summary()`: Aggregate improvement statistics
- ✅ `get_tenant_contribution_stats()`: Per-tenant contribution analysis

## Data Structures

### RoundMetrics
Captures before/after metrics and improvements:
```python
@dataclass
class RoundMetrics:
    round_number: int
    loss_before: float
    loss_after: float
    mae_before: float
    mae_after: float
    loss_delta: float          # Negative = improvement
    mae_delta: float           # Negative = improvement
    loss_improvement_pct: float  # Positive = improvement
    mae_improvement_pct: float   # Positive = improvement
```

### RoundContribution
Links tenants to round improvements:
```python
@dataclass
class RoundContribution:
    round_number: int
    contributing_tenants: List[str]
    tenant_count: int
    round_timestamp: datetime
    improvement_achieved: bool
    metrics: RoundMetrics
```

### ModelVersion (Enhanced)
Extended with improvement tracking:
```python
@dataclass
class ModelVersion:
    version: str
    round_number: int
    participating_tenants: List[str]
    timestamp: datetime
    loss: float
    mae: float
    # New fields
    loss_before: Optional[float]
    mae_before: Optional[float]
    loss_delta: Optional[float]
    mae_delta: Optional[float]
    loss_improvement_pct: Optional[float]
    mae_improvement_pct: Optional[float]
```

## API Reference

### Registering Models with Improvement Tracking

```python
from model_registry import ModelRegistry

registry = ModelRegistry(registry_path="./model_registry")

# Register with before/after metrics
version = registry.register_version(
    round_number=1,
    participating_tenants=["hospital_a", "hospital_b", "hospital_c"],
    loss=0.720,
    mae=0.540,
    loss_before=0.850,  # Baseline
    mae_before=0.620    # Baseline
)
```

**Automatic calculations:**
- ✓ Delta: `loss_delta = 0.720 - 0.850 = -0.130` (improved!)
- ✓ Percentage: `loss_improvement_pct = ((0.850 - 0.720) / 0.850) * 100 = +15.29%`

### API: get_performance_over_rounds()

Get complete performance timeline across all rounds.

```python
performance = registry.get_performance_over_rounds()

for round_data in performance:
    print(f"Round {round_data['round_number']}")
    print(f"  Loss: {round_data['loss_before']} → {round_data['loss']}")
    print(f"  Improvement: {round_data['loss_improvement_pct']:+.2f}%")
```

**Returns:**
```python
[
    {
        "round_number": 1,
        "version": "v1",
        "loss": 0.720,
        "mae": 0.540,
        "timestamp": "2026-02-07T01:22:51.213446",
        "loss_before": 0.850,
        "mae_before": 0.620,
        "loss_delta": -0.130,
        "mae_delta": -0.080,
        "loss_improvement_pct": 15.29,
        "mae_improvement_pct": 12.90
    },
    # ... more rounds
]
```

### API: get_round_contribution_metadata()

Get tenant contribution details for a specific round.

```python
contrib = registry.get_round_contribution_metadata(round_number=1)

print(f"Tenants: {contrib['contributing_tenants']}")
print(f"Improved: {contrib['improvement_achieved']}")
print(f"Loss Δ: {contrib['metrics']['loss_delta']}")
```

**Returns:**
```python
{
    "round_number": 1,
    "contributing_tenants": ["hospital_a", "hospital_b", "hospital_c"],
    "tenant_count": 3,
    "round_timestamp": "2026-02-07T01:22:51.213446",
    "improvement_achieved": True,
    "metrics": {
        "round_number": 1,
        "loss_before": 0.850,
        "loss_after": 0.720,
        "mae_before": 0.620,
        "mae_after": 0.540,
        "loss_delta": -0.130,
        "mae_delta": -0.080,
        "loss_improvement_pct": 15.29,
        "mae_improvement_pct": 12.90
    }
}
```

### API: get_all_round_contributions()

Get contribution metadata for all rounds.

```python
all_contributions = registry.get_all_round_contributions()

for contrib in all_contributions:
    print(f"Round {contrib['round_number']}: "
          f"{contrib['tenant_count']} tenants, "
          f"Improved: {contrib['improvement_achieved']}")
```

**Returns:** List of contribution dicts sorted by round number.

### API: get_improvement_summary()

Get aggregate improvement statistics across all rounds.

```python
summary = registry.get_improvement_summary()

print(f"Total Rounds: {summary['total_rounds']}")
print(f"Loss Improvement Rate: {summary['loss_improvement_rate']:.1%}")
print(f"Total Progress: {summary['initial_loss']} → {summary['final_loss']}")
print(f"Total Improvement: {summary['total_loss_improvement_pct']:+.2f}%")
```

**Returns:**
```python
{
    "total_rounds": 4,
    "rounds_with_loss_improvement": 3,
    "rounds_with_mae_improvement": 4,
    "loss_improvement_rate": 0.75,      # 75% of rounds improved loss
    "mae_improvement_rate": 1.0,         # 100% of rounds improved MAE
    "avg_loss_improvement_pct": 8.30,
    "avg_mae_improvement_pct": 9.19,
    "total_loss_improvement_pct": 30.00,
    "total_mae_improvement_pct": 32.26,
    "initial_loss": 0.850,
    "final_loss": 0.595,
    "initial_mae": 0.620,
    "final_mae": 0.420
}
```

### API: get_tenant_contribution_stats()

Get per-tenant contribution statistics across all rounds.

```python
tenant_stats = registry.get_tenant_contribution_stats()

for tenant_id, stats in tenant_stats.items():
    print(f"{tenant_id}:")
    print(f"  Contributed to {stats['rounds_contributed']} rounds")
    print(f"  Improvement rate: {stats['improvement_rate']:.1%}")
    print(f"  Avg loss improvement: {stats['avg_loss_improvement_pct']:+.2f}%")
```

**Returns:**
```python
{
    "hospital_a": {
        "rounds_contributed": 2,
        "rounds_with_improvement": 2,
        "total_loss_delta": -0.200,
        "total_mae_delta": -0.135,
        "avg_loss_improvement_pct": 12.51,
        "avg_mae_improvement_pct": 11.54,
        "improvement_rate": 1.0
    },
    # ... more tenants
}
```

## Persistence

### Automatic Storage
All metrics and contributions are automatically persisted to:
- **`model_registry/analytics.json`**: Improvement analytics
- **`model_registry/metadata.json`**: Model version metadata

### Analytics File Structure
```json
{
  "round_metrics": {
    "1": {
      "round_number": 1,
      "loss_before": 0.850,
      "loss_after": 0.720,
      "mae_before": 0.620,
      "mae_after": 0.540,
      "loss_delta": -0.130,
      "mae_delta": -0.080,
      "loss_improvement_pct": 15.29,
      "mae_improvement_pct": 12.90
    }
  },
  "round_contributions": {
    "1": {
      "round_number": 1,
      "contributing_tenants": ["hospital_a", "hospital_b", "hospital_c"],
      "tenant_count": 3,
      "round_timestamp": "2026-02-07T01:22:51.213446",
      "improvement_achieved": true,
      "metrics": { /* RoundMetrics */ }
    }
  }
}
```

## Use Cases

### 1. Performance Monitoring
Track model improvements over time:
```python
performance = registry.get_performance_over_rounds()

# Plot improvement trend
import matplotlib.pyplot as plt
rounds = [p['round_number'] for p in performance]
losses = [p['loss'] for p in performance]
plt.plot(rounds, losses)
plt.title('Model Loss Over Rounds')
```

### 2. Tenant Contribution Analysis
Identify which tenants contribute most to improvements:
```python
tenant_stats = registry.get_tenant_contribution_stats()

# Find top contributors
top_contributors = sorted(
    tenant_stats.items(),
    key=lambda x: x[1]['avg_loss_improvement_pct'],
    reverse=True
)

print("Top 3 Contributors:")
for tenant_id, stats in top_contributors[:3]:
    print(f"{tenant_id}: {stats['avg_loss_improvement_pct']:+.2f}% avg improvement")
```

### 3. Regression Detection
Detect when model performance degrades:
```python
for round_num, metrics in registry.round_metrics.items():
    if metrics.loss_delta > 0:  # Positive delta = worse
        print(f"⚠️ Round {round_num}: Loss degraded by {metrics.loss_delta:+.4f}")
        contrib = registry.get_round_contribution_metadata(round_num)
        print(f"   Tenants: {contrib['contributing_tenants']}")
```

### 4. Progress Reporting
Generate stakeholder reports:
```python
summary = registry.get_improvement_summary()

report = f"""
Federated Learning Progress Report

Total Rounds Completed: {summary['total_rounds']}
Overall Improvement:
  - Loss: {summary['initial_loss']:.4f} → {summary['final_loss']:.4f} ({summary['total_loss_improvement_pct']:+.2f}%)
  - MAE:  {summary['initial_mae']:.4f} → {summary['final_mae']:.4f} ({summary['total_mae_improvement_pct']:+.2f}%)

Success Rate:
  - Loss improvements: {summary['loss_improvement_rate']:.1%}
  - MAE improvements: {summary['mae_improvement_rate']:.1%}
"""
print(report)
```

## Demo

Run the demonstration:
```bash
cd saas
python demo_model_analytics.py
```

Output includes:
- Round-by-round training simulation
- Before/after metrics with deltas
- Performance timeline visualization
- Contribution metadata queries
- Aggregate improvement statistics
- Per-tenant contribution analysis

## Benefits

### 📊 Transparency
- Complete visibility into model improvements
- Clear attribution of improvements to rounds and tenants

### 📈 Analytics
- Track progress over time
- Identify effective vs. ineffective rounds
- Analyze tenant contribution quality

### 🔍 Debugging
- Detect performance regressions
- Identify problematic data sources
- Validate federated learning effectiveness

### 📋 Reporting
- Generate stakeholder reports
- Demonstrate ROI of federated learning
- Audit trail for compliance

### 🎯 Optimization
- Prioritize high-quality tenants
- Adjust training strategies
- Optimize round composition

## Integration Example

```python
from model_registry import ModelRegistry
from orchestrator import Orchestrator

# Initialize
registry = ModelRegistry()
orchestrator = Orchestrator(tenant_manager, min_quorum=2)

# Track baseline
baseline_loss = 0.850
baseline_mae = 0.620

# Training round
round_id = orchestrator.create_round(round_number=1)
# ... train model ...
new_loss = 0.720
new_mae = 0.540

# Register with improvement tracking
round_metadata = orchestrator.get_round_status(round_id)
participants = [p.tenant_id for p in orchestrator._rounds[round_id].participants]

version = registry.register_version(
    round_number=1,
    participating_tenants=participants,
    loss=new_loss,
    mae=new_mae,
    loss_before=baseline_loss,
    mae_before=baseline_mae
)

# Query improvements
summary = registry.get_improvement_summary()
print(f"Improvement: {summary['avg_loss_improvement_pct']:+.2f}%")
```

## Best Practices

1. **Always provide before metrics**: Enable full analytics by providing `loss_before` and `mae_before`
2. **Track from baseline**: Start with initial model metrics for complete timeline
3. **Monitor regressions**: Check for positive deltas indicating performance degradation
4. **Analyze tenant contributions**: Use tenant stats to optimize participant selection
5. **Archive analytics**: Backup `analytics.json` for long-term analysis

## File Structure

```
model_registry/
├── analytics.json      # Improvement analytics (round metrics + contributions)
├── metadata.json       # Model version metadata
└── README.md          # This documentation
```

## Metrics Interpretation

### Delta Values
- **Negative delta**: Model improved (loss/MAE decreased) ✅
- **Positive delta**: Model degraded (loss/MAE increased) ⚠️
- **Zero delta**: No change

### Improvement Percentages
- **Positive percentage**: Model improved ✅
- **Negative percentage**: Model degraded ⚠️
- **Higher absolute value**: Larger change

### Example
```
Loss: 0.850 → 0.720
Delta: -0.130 (negative = good)
Improvement: +15.29% (positive = good)
```
