# Explainable Tenant Selection for Federated Learning

## Overview

The enhanced federated orchestration system provides **explainable tenant selection** with comprehensive logging, fairness guarantees, and analytics capabilities. Every tenant selection decision is logged with a clear reason, enabling transparency, compliance, and optimization.

## Features

### 1. **Intelligent Selection Algorithm**
- **Fairness-based**: Selects tenants who have participated less frequently
- **Rotation-based**: Prioritizes tenants who haven't participated recently
- **Availability-based**: Selects available and active tenants
- **Quota-aware**: Respects maximum tenant limits per round

### 2. **Comprehensive Logging**
Each tenant is logged for every round with:
- ✅ **Selection status**: selected or skipped
- 📝 **Reason**: specific cause (availability, fairness, rotation, quota)
- ⏰ **Timestamp**: when the decision was made
- 📊 **Metadata**: additional context (participation count, recency, etc.)

### 3. **Persistent Metadata Storage**
- Automatically saves selection logs to disk
- JSON format for easy analysis
- One file per round with complete decision history
- Location: `./selection_logs/round_<number>_<id>.json`

### 4. **Analytics API**
Comprehensive analytics capabilities:
- Per-tenant selection history
- Fairness metrics across all tenants
- Selection reason distribution
- Rotation effectiveness analysis
- Timeline of selections

## Selection Reasons

| Reason | Description |
|--------|-------------|
| `selected_available` | Tenant is available and selected |
| `selected_fairness` | Selected to maintain fairness (low participation count) |
| `selected_rotation` | Selected due to rotation policy (hasn't participated recently) |
| `skipped_unavailable` | Tenant is not available or inactive |
| `skipped_fairness` | Skipped due to fairness limits (high participation) |
| `skipped_rotation` | Skipped due to recent participation |
| `skipped_quota` | Skipped because round quota is filled |

## Usage

### Basic Usage

```python
from orchestrator import Orchestrator
from tenant_manager import TenantManager

# Initialize
tm = TenantManager()
orchestrator = Orchestrator(tm, min_quorum=2, selection_log_dir="./selection_logs")

# Create tenants
tenant_ids = []
for name in ["Hospital_A", "Hospital_B", "Hospital_C"]:
    tid = tm.create_tenant(name=name, owner=f"owner_{name}")
    tenant_ids.append(tid)

# Create round with automatic explainable selection
round_id = orchestrator.create_round(round_number=1, max_tenants=2)

# Get selection logs
logs = orchestrator.get_selection_logs_for_round(round_id)
for log in logs:
    print(f"{log.tenant_id}: {'SELECTED' if log.selected else 'SKIPPED'} - {log.reason.value}")
```

### Accessing Selection Metadata

```python
# Get metadata for specific round
metadata = orchestrator.get_selection_metadata(round_id)
print(f"Selected: {metadata.selected_count}/{metadata.total_tenants}")
print(f"Timestamp: {metadata.selection_timestamp}")

# Get tenant-specific history
history = orchestrator.get_tenant_selection_history(tenant_id)
for entry in history:
    print(f"Round {entry['round_number']}: {entry['reason']}")
```

### Analytics

```python
from selection_analytics import SelectionAnalytics

# Initialize analytics
analytics = SelectionAnalytics(log_dir="./selection_logs")

# Get fairness report
fairness = analytics.get_fairness_report()
print(f"Mean selection rate: {fairness['fairness_metrics']['mean_selection_rate']:.2%}")
print(f"Fairness (CV): {fairness['fairness_metrics']['coefficient_of_variation']:.4f}")

# Get tenant summary
summary = analytics.get_tenant_summary(tenant_id)
print(f"Selection rate: {summary.selection_rate:.2%}")
print(f"Reasons: {summary.reasons_breakdown}")

# Export comprehensive report
report_path = analytics.export_analytics_report("report.json")
```

### Using Orchestrator Analytics

```python
# Get overall analytics
analytics = orchestrator.get_selection_analytics()

print(f"Total rounds: {analytics['total_rounds']}")
print(f"Selection reasons: {analytics['selection_reasons']}")
print(f"Fairness metrics: {analytics['fairness_metrics']}")

# Access per-tenant statistics
for tenant_id, stats in analytics['tenant_statistics'].items():
    print(f"{tenant_id}: {stats['selection_rate']:.2%} selection rate")
```

## Selection Log Format

Each persisted log file contains:

```json
{
  "round_id": "abc123...",
  "round_number": 1,
  "selection_timestamp": "2026-02-07T10:30:00",
  "total_tenants": 5,
  "selected_count": 3,
  "skipped_count": 2,
  "selection_logs": [
    {
      "tenant_id": "tenant_123",
      "selected": true,
      "reason": "selected_rotation",
      "timestamp": "2026-02-07T10:30:00",
      "metadata": {
        "recency": 3,
        "participation_count": 1
      }
    },
    {
      "tenant_id": "tenant_456",
      "selected": false,
      "reason": "skipped_quota",
      "timestamp": "2026-02-07T10:30:00",
      "metadata": {
        "quota_filled": 3,
        "max_tenants": 3
      }
    }
  ]
}
```

## Fairness Metrics

The system tracks several fairness metrics:

- **Mean Selection Rate**: Average selection rate across all tenants
- **Standard Deviation**: Measure of selection rate variance
- **Coefficient of Variation (CV)**: Normalized fairness measure (lower = fairer)
  - CV < 0.2: Excellent fairness
  - CV 0.2-0.5: Good fairness
  - CV > 0.5: Needs improvement
- **Min/Max Selection Rates**: Range of participation

## Rotation Policy

The rotation algorithm ensures:

1. **New tenants get priority**: Tenants who have never participated are selected first
2. **Recent participation is tracked**: Tenants who participated in the last 2 rounds are deprioritized
3. **Fairness is maintained**: Among eligible tenants, those with lower participation counts are prioritized
4. **Transparency**: Every decision is logged with the specific reason

## Use Cases

### Compliance & Auditing
- Complete audit trail of all selection decisions
- Explainable AI for regulatory compliance
- Transparent fairness guarantees

### Optimization
- Identify selection biases
- Tune rotation parameters
- Balance participation across tenants

### Debugging
- Understand why specific tenants were/weren't selected
- Verify fairness policies are working
- Track tenant participation patterns

### Analytics & Reporting
- Generate fairness reports for stakeholders
- Monitor tenant engagement
- Analyze selection effectiveness over time

## Demo

Run the demonstration:

```bash
python demo_explainable_selection.py
```

This will:
1. Create multiple tenants
2. Run several FL rounds with explainable selection
3. Display selection decisions with reasons
4. Show tenant-specific history
5. Generate analytics reports

## API Reference

### Orchestrator Methods

#### `create_round(round_number, tenant_subset=None, max_tenants=None)`
Create a new FL round with explainable tenant selection.

#### `get_selection_metadata(round_id)`
Get complete selection metadata for a round.

#### `get_selection_logs_for_round(round_id)`
Get selection logs for a specific round.

#### `get_tenant_selection_history(tenant_id)`
Get selection history for a specific tenant.

#### `get_selection_analytics()`
Get comprehensive analytics across all rounds.

### SelectionAnalytics Methods

#### `load_round_logs(round_number)`
Load selection logs for a specific round number.

#### `get_tenant_summary(tenant_id)`
Get selection summary for a specific tenant.

#### `get_fairness_report()`
Generate comprehensive fairness report.

#### `get_selection_timeline()`
Get chronological timeline of all selections.

#### `get_reason_distribution()`
Get distribution of selection reasons.

#### `export_analytics_report(output_file)`
Export comprehensive analytics to JSON file.

#### `get_rotation_effectiveness()`
Analyze rotation policy effectiveness.

## Configuration

```python
orchestrator = Orchestrator(
    tenant_manager=tm,
    min_quorum=2,  # Minimum tenants required per round
    selection_log_dir="./selection_logs"  # Where to persist logs
)
```

## Benefits

1. **Transparency**: Every decision is explainable
2. **Fairness**: Algorithmic guarantees for balanced participation
3. **Compliance**: Complete audit trails
4. **Optimization**: Data-driven insights for improvement
5. **Trust**: Tenants can verify fair treatment
6. **Debugging**: Easy troubleshooting of selection issues

## Future Enhancements

- Weighted selection based on data quality
- Tenant-defined availability schedules
- Advanced fairness constraints (e.g., geographic balance)
- Real-time selection dashboards
- Integration with monitoring systems
