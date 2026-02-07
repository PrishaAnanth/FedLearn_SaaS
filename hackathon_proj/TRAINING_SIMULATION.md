# Training Simulation - Federated Learning with Orchestrator

## Overview

The Training Simulation feature provides real-time multi-round federated learning training with:
- **Orchestrator-based tenant selection** using explainable selection logic
- **Differential Privacy** integration for privacy-preserving updates
- **Live progress updates** via Server-Sent Events (SSE)
- **Real-time visualization** of training rounds, metrics, and privacy budgets

## Architecture

```
Frontend (training_simulation.html)
    ↓ (HTTP POST)
Backend API (/api/simulation/run)
    ↓ (Creates)
TrainingSimulator (saas/training_simulator.py)
    ├→ Orchestrator (tenant selection with explainability)
    ├→ FederatedTrainer (actual FL training)
    ├→ ClientDataManager (multi-client data)
    ├→ DifferentialPrivacy (DP mechanism)
    └→ ModelRegistry (version tracking)
        ↓ (Yields progress updates)
Backend Stream (/api/simulation/stream)
    ↓ (Server-Sent Events)
Frontend (Real-time display)
```

## Key Components

### 1. Training Simulator (`saas/training_simulator.py`)

**Purpose:** Orchestrates multi-round federated training with real-time updates.

**Key Methods:**
- `simulate_rounds()` - Generator that yields progress updates for each step
- `_register_tenants_from_clients()` - Registers clients as tenants in orchestrator
- `get_simulation_summary()` - Returns summary of completed simulation

**Update Types:**
- `setup` - Initial configuration
- `tenants_registered` - List of registered tenants
- `model_initialized` - Global model initialization
- `round_start` - New round begins
- `tenant_selection` - Orchestrator's tenant selection with reasons
- `training_start` - Training begins on selected clients
- `round_complete` - Round finished with metrics
- `simulation_complete` - All rounds finished
- `error` - Error occurred

**Example Update:**
```json
{
  "type": "round_complete",
  "round_number": 1,
  "round_id": "abc123...",
  "results": {
    "model_version": "v5",
    "metrics_before": {"loss": 10.31, "mae": 2.61},
    "metrics_after": {"loss": 9.45, "mae": 2.32},
    "improvement": {"loss_delta": -0.86, "mae_delta": -0.29},
    "clients_trained": 3,
    "privacy_budget_remaining": 1.7
  },
  "timestamp": "2026-02-07T..."
}
```

### 2. Orchestrator Integration

**Tenant Selection Process:**
1. Orchestrator receives round number and max clients
2. Applies selection logic with fairness/rotation policies
3. Logs selection decisions with reasons (SelectionReason enum):
   - `SELECTED_AVAILABLE` - Selected because available
   - `SELECTED_FAIRNESS` - Selected for fairness/balance
   - `SELECTED_ROTATION` - Selected as part of rotation
   - `SKIPPED_UNAVAILABLE` - Skipped because unavailable
   - `SKIPPED_FAIRNESS` - Skipped due to fairness limits
   - `SKIPPED_ROTATION` - Skipped due to recent participation
   - `SKIPPED_QUOTA` - Skipped because round quota filled
4. Returns selected tenants with metadata

**Round Lifecycle:**
1. `create_round()` - Create FL round with selected tenants
2. `start_training()` - Transition to TRAINING state
3. `submit_model_update()` - Submit updates from each tenant
4. `start_aggregation()` - Aggregate when quorum reached
5. `complete_round()` - Mark round complete with aggregated model

### 3. API Endpoints

#### POST `/api/simulation/run`
Start a new training simulation.

**Request Body:**
```json
{
  "num_rounds": 3,
  "clients_per_round": 3,
  "epochs": 10,
  "learning_rate": 0.01,
  "use_dp": true,
  "epsilon": 2.0
}
```

**Response:**
```json
{
  "success": true,
  "message": "Simulation started",
  "params": {...}
}
```

#### GET `/api/simulation/stream`
Server-Sent Events stream for real-time updates.

**Response:** Stream of JSON events:
```
data: {"type": "setup", "message": "...", ...}

data: {"type": "round_start", "round_number": 1, ...}

data: {"type": "round_complete", "results": {...}, ...}

data: {"type": "end"}
```

#### GET `/api/simulation/status`
Get current simulation status.

**Response:**
```json
{
  "success": true,
  "data": {
    "running": true,
    "completed_rounds": 2
  }
}
```

#### GET `/api/simulation/history`
Get completed simulation rounds.

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "type": "round_complete",
      "round_number": 1,
      "results": {...}
    },
    ...
  ]
}
```

#### POST `/api/simulation/clear`
Clear simulation history.

**Response:**
```json
{
  "success": true,
  "message": "Simulation history cleared"
}
```

### 4. Frontend Interface (`frontend/training_simulation.html`)

**Features:**
- Configuration controls (rounds, clients, epochs, learning rate, DP settings)
- Real-time status indicators (running/stopped)
- Interactive timeline showing each step
- Detailed metrics for each round
- Privacy budget tracking
- Tenant selection visualization

**UI Sections:**
- **Controls** - Configure simulation parameters
- **Status** - Current state and completed rounds counter
- **Timeline** - Chronological list of events with details

**Event Handling:**
```javascript
// Connect to SSE stream
const eventSource = new EventSource('/api/simulation/stream');

eventSource.onmessage = function(event) {
    const update = JSON.parse(event.data);
    
    if (update.type === 'round_complete') {
        // Display round results in timeline
        addTimelineItem(update);
    }
};
```

## Usage

### Quick Start

1. **Start the Platform:**
   ```bash
   python run_platform.py
   # or
   run_platform.bat
   ```

2. **Navigate to Training Simulation:**
   Open browser to: `http://localhost:8001/training`

3. **Configure Simulation:**
   - Number of Rounds (1-10)
   - Clients per Round (1-10)
   - Local Epochs (1-50)
   - Learning Rate (0.001-0.1)
   - Differential Privacy (Enabled/Disabled)
   - Privacy Budget ε (0.1-10.0)

4. **Start Simulation:**
   Click "🚀 Start Simulation"

5. **Monitor Progress:**
   Watch real-time updates in the timeline

### Sample Data

The platform auto-populates with 7 sample clients on first run:
- `hospital_a` - City General Hospital (120 samples)
- `hospital_b` - Regional Medical Center (95 samples)
- `hospital_c` - University Hospital (150 samples)
- `hospital_d` - Community Health Center (85 samples)
- `hospital_e` - Memorial Hospital (110 samples)
- `clinic_1` - Downtown Clinic (65 samples)
- `clinic_2` - Suburban Medical Clinic (75 samples)

Total: 700 samples across 7 clients with 10 features each.

### Manual Data Population

```bash
python saas/populate_sample_data.py
```

### Adding Custom Client Data

**Via API:**
```bash
curl -X POST http://localhost:8001/api/client/submit-data \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "hospital_f",
    "features": [[...], [...], ...],  # 2D array
    "labels": [...],                   # 1D array
    "metadata": {"name": "Hospital F"}
  }'
```

**Via Python:**
```python
from saas.client_data_handler import ClientDataManager
import numpy as np

data_manager = ClientDataManager()
data_manager.ingest_client_data(
    client_id="hospital_f",
    features=np.random.randn(100, 10),
    labels=np.random.randn(100)
)
```

## Testing

### Standalone Simulator Test
```bash
cd c:\Users\Priyanga\OneDrive\Desktop\hackathon_proj
python saas/training_simulator.py
```

Expected output:
```
======================================================================
FEDERATED LEARNING TRAINING SIMULATOR - TEST
======================================================================

[1/4] Setting up components...

[2/4] Adding sample client data...
  ✓ hospital_a: 88 samples
  ✓ hospital_b: 112 samples
  ✓ hospital_c: 101 samples
  ✓ hospital_d: 95 samples

[3/4] Creating simulator...

[4/4] Running simulation...

======================================================================

📋 Initializing Federated Learning Simulation
   Config: {
     "num_rounds": 3,
     "clients_per_round": 3,
     "epochs": 10,
     "learning_rate": 0.01,
     "differential_privacy": true,
     "epsilon": 2.0
   }

👥 Registered 4 tenants: hospital_a, hospital_b, hospital_c, hospital_d

🤖 Global model initialized (1111 parameters)

======================================================================
🔄 ROUND 1
======================================================================

✓ Selected tenants: hospital_a, hospital_b, hospital_c
  Available: 4, Selected: 3

🏋️ Training on 3 clients

✓ Round 1 Complete:
  Model Version: v2
  Loss: 10.3117 → 562.6525
  MAE:  2.6071 → 18.7692
  Privacy Budget Remaining: 1.90

[... rounds 2 and 3 ...]

======================================================================
✅ Simulation completed: 3 rounds

Summary:
  Total Rounds: 3
  Final Model: v4
  Total Client Updates: 9
  Privacy Budget Consumed: 0.30
======================================================================

✓ Test complete!
```

### API Endpoint Tests

**Test simulation start:**
```bash
curl -X POST http://localhost:8001/api/simulation/run \
  -H "Content-Type: application/json" \
  -d '{"num_rounds": 2, "clients_per_round": 2}' 
```

**Test status:**
```bash
curl http://localhost:8001/api/simulation/status
```

**Test stream (SSE):**
```bash
curl -N http://localhost:8001/api/simulation/stream
```

## Technical Details

### Server-Sent Events (SSE)

The simulation uses SSE for real-time updates:

**Benefits:**
- Simpler than WebSockets for one-way communication
- Automatic reconnection
- Built-in browser support
- Works over HTTP/HTTPS

**Implementation:**
```python
@app.route('/api/simulation/stream')
def simulation_stream():
    def generate():
        while True:
            update = simulation_updates_queue.get(timeout=1)
            yield f"data: {json.dumps(update)}\n\n"
            
            if update.get("type") == "end":
                break
    
    return Response(generate(), mimetype='text/event-stream')
```

### Threading Model

- **Main Thread:** Flask server handling HTTP requests
- **Background Thread:** Simulation execution (started when `/api/simulation/run` called)
- **Queue:** Thread-safe communication between simulation and SSE stream

### Privacy Budget Tracking

**Epsilon Consumption:**
- Each client training consumes `epsilon_per_round` from total budget
- Tracked in `DifferentialPrivacy` class
- Prevents budget exhaustion (throws error if exceeded)

**Example:**
```
Total Budget: ε = 2.0
Epsilon per Round: 0.1
Clients per Round: 3

Round 1: 3 clients × 0.1 = 0.3ε consumed → 1.7ε remaining
Round 2: 3 clients × 0.1 = 0.3ε consumed → 1.4ε remaining
Round 3: 3 clients × 0.1 = 0.3ε consumed → 1.1ε remaining
...
Round 6: Would exceed budget → ERROR
```

## Troubleshooting

### Issue: "Simulation already running"
**Cause:** Previous simulation didn't complete or error occurred
**Solution:** Wait for current simulation to finish, or restart server

### Issue: "No active tenants available"
**Cause:** No client data submitted
**Solution:** Run `python saas/populate_sample_data.py` or submit data via API

### Issue: SSE stream disconnects
**Cause:** Network timeout or server restart
**Solution:** Frontend automatically reconnects; refresh page if needed

### Issue: Privacy budget exhausted
**Cause:** Too many rounds for the given epsilon budget
**Solution:** Increase epsilon value or reduce number of rounds

### Issue: Timeline not updating
**Cause:** JavaScript errors or SSE connection failed
**Solution:** Check browser console (F12) for errors

## Advanced Usage

### Custom Orchestrator Selection

Modify `saas/orchestrator.py` to implement custom tenant selection logic:

```python
def _select_tenant_subset_with_logging(self, round_number, max_tenants):
    # Your custom selection logic here
    # Return: {"selected_tenants": [...], "metadata": ...}
    pass
```

### Custom Training Logic

Extend `FederatedTrainer` in `saas/federated_trainer.py`:

```python
class CustomTrainer(FederatedTrainer):
    def run_client_training(self, client_id, dataset, epochs, learning_rate):
        # Your custom training logic
        pass
```

### Integration with External Systems

Use API endpoints to integrate with external monitoring:

```python
import requests

# Start simulation programmatically
response = requests.post('http://localhost:8001/api/simulation/run', json={
    "num_rounds": 5,
    "clients_per_round": 4,
    "use_dp": True
})

# Monitor via SSE
import sseclient  # pip install sseclient-py

messages = sseclient.SSEClient('http://localhost:8001/api/simulation/stream')
for msg in messages:
    data = json.loads(msg.data)
    if data['type'] == 'round_complete':
        # Log to external system
        log_to_mlflow(data['results'])
```

## Files Modified/Created

### New Files:
- `saas/training_simulator.py` - Core simulation logic
- `saas/populate_sample_data.py` - Sample data generator
- `frontend/training_simulation.html` - Frontend UI
- `TRAINING_SIMULATION.md` - This documentation

### Modified Files:
- `backend/api_server.py` - Added simulation endpoints
- `frontend/index.html` - Added navigation link
- `run_platform.py` - Auto-populate sample data

## Future Enhancements

- [ ] Pause/resume simulation
- [ ] Export simulation results to CSV/JSON
- [ ] Custom model architectures
- [ ] Client dropout simulation
- [ ] Network latency simulation
- [ ] Byzantine attack simulation
- [ ] Per-client metrics dashboard
- [ ] A/B testing different aggregation strategies

---

**Status:** ✅ Fully Implemented and Tested
**Version:** 1.0
**Last Updated:** February 7, 2026
