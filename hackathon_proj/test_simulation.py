"""
Test script to run training simulation and view real-time updates
"""
import requests
import json
import time
import sys

API_BASE = "http://localhost:8001"

def start_simulation():
    """Start a federated learning simulation"""
    print("\n" + "="*70)
    print("STARTING FEDERATED LEARNING SIMULATION")
    print("="*70)
    
    config = {
        "num_rounds": 2,
        "clients_per_round": 3,
        "epochs": 5,
        "learning_rate": 0.01,
        "use_dp": True,
        "epsilon": 2.0
    }
    
    print(f"\nConfiguration:")
    for key, value in config.items():
        print(f"  {key}: {value}")
    
    response = requests.post(f"{API_BASE}/api/simulation/run", json=config)
    result = response.json()
    
    if result.get("success"):
        print(f"\n✓ {result['message']}")
    else:
        print(f"\n✗ Error: {result.get('error')}")
        return False
    
    return True

def watch_simulation():
    """Watch simulation progress via Server-Sent Events"""
    print("\n" + "="*70)
    print("WATCHING TRAINING PROGRESS (Real-time Updates)")
    print("="*70 + "\n")
    
    try:
        response = requests.get(f"{API_BASE}/api/simulation/stream", stream=True, timeout=60)
        
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    data_str = line_str[6:]  # Remove 'data: ' prefix
                    try:
                        update = json.loads(data_str)
                        display_update(update)
                        
                        # Stop if simulation ends
                        if update.get('type') == 'end':
                            break
                            
                    except json.JSONDecodeError:
                        continue
                        
    except KeyboardInterrupt:
        print("\n\nStopped watching simulation.")
    except Exception as e:
        print(f"\nError watching simulation: {e}")

def display_update(update):
    """Display a simulation update"""
    update_type = update.get('type', 'unknown')
    timestamp = update.get('timestamp', '')
    
    if update_type == 'setup':
        print("\n📋 Simulation Setup")
        print(f"   {update.get('message', '')}")
        config = update.get('config', {})
        for key, value in config.items():
            print(f"     • {key}: {value}")
    
    elif update_type == 'tenants_registered':
        tenants = update.get('tenants', [])
        print(f"\n👥 Registered {len(tenants)} Tenants")
        print(f"   {', '.join(tenants)}")
    
    elif update_type == 'model_initialized':
        params = update.get('model_params', 0)
        print(f"\n🤖 Global Model Initialized ({params} parameters)")
    
    elif update_type == 'round_start':
        round_num = update.get('round_number', 0)
        print(f"\n{'='*70}")
        print(f"🔄 ROUND {round_num}")
        print('='*70)
    
    elif update_type == 'tenant_selection':
        tenants = update.get('selected_tenants', [])
        available = update.get('available_tenants', 0)
        selected = update.get('selected_count', 0)
        print(f"\n✓ Selected {selected}/{available} Tenants:")
        print(f"   {', '.join(tenants)}")
    
    elif update_type == 'training_start':
        num_clients = update.get('num_clients', 0)
        print(f"\n🏋️  Training on {num_clients} clients...")
    
    elif update_type == 'round_complete':
        round_num = update.get('round_number', 0)
        results = update.get('results', {})
        
        print(f"\n✓ Round {round_num} Complete:")
        print(f"   Model Version: {results.get('model_version', 'N/A')}")
        
        metrics_before = results.get('metrics_before', {})
        metrics_after = results.get('metrics_after', {})
        improvement = results.get('improvement', {})
        
        print(f"   Loss:  {metrics_before.get('loss', 0):.4f} → {metrics_after.get('loss', 0):.4f} (Δ {improvement.get('loss_delta', 0):.4f})")
        print(f"   MAE:   {metrics_before.get('mae', 0):.4f} → {metrics_after.get('mae', 0):.4f} (Δ {improvement.get('mae_delta', 0):.4f})")
        print(f"   Clients Trained: {results.get('clients_trained', 0)}")
        print(f"   Privacy Budget Remaining: {results.get('privacy_budget_remaining', 0):.2f}")
    
    elif update_type == 'simulation_complete':
        summary = update.get('summary', {})
        print(f"\n{'='*70}")
        print(f"✅ SIMULATION COMPLETE")
        print('='*70)
        print(f"   Total Rounds: {summary.get('total_rounds', 0)}")
        print(f"   Final Model: {summary.get('final_model_version', 'N/A')}")
        print(f"   Total Client Updates: {summary.get('total_client_updates', 0)}")
        print(f"   Privacy Budget Consumed: {summary.get('privacy_budget_consumed', 0):.2f}")
        print('='*70 + "\n")
    
    elif update_type == 'error':
        print(f"\n✗ Error: {update.get('message', 'Unknown error')}")
    
    elif update_type == 'info':
        print(f"   ℹ️  {update.get('message', '')}")
    
    elif update_type == 'heartbeat':
        # Don't display heartbeat messages
        pass
    
    elif update_type == 'end':
        print("\n[Stream ended]")

def check_status():
    """Check simulation status"""
    response = requests.get(f"{API_BASE}/api/simulation/status")
    result = response.json()
    
    if result.get('success'):
        data = result.get('data', {})
        running = data.get('running', False)
        completed = data.get('completed_rounds', 0)
        
        status = "RUNNING" if running else "STOPPED"
        print(f"\nStatus: {status}")
        print(f"Completed Rounds: {completed}")

if __name__ == "__main__":
    print("\n" + "="*70)
    print("FEDERATED LEARNING TRAINING SIMULATION - TEST")
    print("="*70)
    
    # Check if simulation is already running
    check_status()
    
    # Start new simulation
    if start_simulation():
        time.sleep(1)  # Give server a moment to start
        watch_simulation()
    
    print("\n✓ Test complete!\n")
