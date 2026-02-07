"""
Flask API Server for Federated Learning Analytics

Serves model registry analytics data to the frontend dashboard.
"""

from flask import Flask, jsonify, request, send_file, send_from_directory, Response, stream_with_context
from flask_cors import CORS
import sys
import os
import numpy as np
from pathlib import Path
import json
import threading
import queue

# Add parent directory to path to import model_registry
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'saas'))

from model_registry import ModelRegistry
from client_data_handler import ClientDataManager, SimpleLinearModel
from federated_trainer import FederatedTrainer
from differential_privacy import DifferentialPrivacy
from training_simulator import TrainingSimulator
from tenant_manager import TenantManager

app = Flask(__name__, static_folder='../frontend', static_url_path='/static')
CORS(app)  # Enable CORS for frontend access

# Get the frontend directory path
FRONTEND_DIR = Path(__file__).parent.parent / 'frontend'

# Initialize components
registry = ModelRegistry(registry_path="./saas/model_registry")
data_manager = ClientDataManager()
trainer: FederatedTrainer = None  # Initialized when first client submits data
tenant_manager = TenantManager()
simulator: TrainingSimulator = None

# Simulation state management
simulation_running = False
simulation_updates_queue = queue.Queue()
simulation_thread = None
simulation_history = []


# ============================================================================
# FRONTEND SERVING
# ============================================================================

@app.route('/', methods=['GET'])
def serve_index():
    """Serve the main dashboard page"""
    return send_from_directory(FRONTEND_DIR, 'index.html')

@app.route('/analytics', methods=['GET'])
def serve_analytics():
    """Serve the analytics page"""
    return send_from_directory(FRONTEND_DIR, 'fl_analytics.html')

@app.route('/training', methods=['GET'])
def serve_training():
    """Serve the training simulation page"""
    return send_from_directory(FRONTEND_DIR, 'training_simulation.html')

@app.route('/<path:filename>')
def serve_static(filename):
    """Serve static files (CSS, JS, etc.)"""
    try:
        return send_from_directory(FRONTEND_DIR, filename)
    except Exception as e:
        return jsonify({"error": f"File not found: {filename}"}), 404

# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.route('/api/performance', methods=['GET'])
def get_performance():
    """Get performance metrics over all rounds"""
    try:
        performance = registry.get_performance_over_rounds()
        return jsonify({
            "success": True,
            "data": performance
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/improvement-summary', methods=['GET'])
def get_improvement_summary():
    """Get improvement summary statistics"""
    try:
        summary = registry.get_improvement_summary()
        return jsonify({
            "success": True,
            "data": summary
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/tenant-stats', methods=['GET'])
def get_tenant_stats():
    """Get tenant contribution statistics"""
    try:
        stats = registry.get_tenant_contribution_stats()
        # Convert to list format for easier frontend consumption
        tenant_list = [
            {
                "tenant_id": tid,
                **stats_data
            }
            for tid, stats_data in stats.items()
        ]
        return jsonify({
            "success": True,
            "data": tenant_list
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/round-contributions', methods=['GET'])
def get_round_contributions():
    """Get all round contributions"""
    try:
        contributions = registry.get_all_round_contributions()
        return jsonify({
            "success": True,
            "data": contributions
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    """API health check"""
    try:
        total_rounds = len(registry.versions)
        tenant_stats = registry.get_tenant_contribution_stats()
        total_tenants = len(tenant_stats)
        return jsonify({
            "success": True,
            "status": "healthy",
            "total_rounds": total_rounds,
            "total_metrics": len(registry.round_metrics),
            "total_tenants": total_tenants
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "status": "unhealthy",
            "error": str(e)
        }), 500


@app.route('/api/tenants', methods=['GET'])
def get_tenants():
    """Get all tenant information"""
    try:
        tenant_stats_dict = registry.get_tenant_contribution_stats()
        
        # Convert dict to list and enrich with additional metadata
        tenants_data = []
        for tenant_id, stats in tenant_stats_dict.items():
            tenants_data.append({
                "tenant_id": tenant_id,
                "rounds_contributed": stats["rounds_contributed"],
                "improvement_rate": stats["improvement_rate"],
                "avg_loss_improvement_pct": stats["avg_loss_improvement_pct"],
                "avg_mae_improvement_pct": stats["avg_mae_improvement_pct"],
                "status": "active" if stats["rounds_contributed"] > 0 else "inactive",
                "impact": "high" if stats["improvement_rate"] >= 0.8 else "medium" if stats["improvement_rate"] >= 0.5 else "low"
            })
        
        return jsonify({
            "success": True,
            "data": tenants_data,
            "total": len(tenants_data)
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/models', methods=['GET'])
def get_models():
    """Get model registry information"""
    try:
        performance = registry.get_performance_over_rounds()
        
        models_data = []
        for perf in performance:
            models_data.append({
                "version": perf["version"],
                "round_number": perf["round_number"],
                "timestamp": perf["timestamp"],
                "mae": perf["mae"],
                "loss": perf["loss"],
                "mae_improvement_pct": perf.get("mae_improvement_pct", 0),
                "loss_improvement_pct": perf.get("loss_improvement_pct", 0),
                "status": "improved" if perf.get("mae_improvement_pct", 0) > 0 else "degraded" if perf.get("mae_improvement_pct", 0) < 0 else "stable"
            })
        
        return jsonify({
            "success": True,
            "data": models_data,
            "total": len(models_data)
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/client/submit-data', methods=['POST'])
def submit_client_data():
    """
    CLIENT DATA SUBMISSION - Accept training data from clients
    
    POST body:
    {
        "client_id": "hospital_a",
        "features": [[...], [...], ...],  # 2D array
        "labels": [...],                   # 1D array
        "metadata": {...}                  # Optional
    }
    """
    try:
        data = request.get_json()
        
        # Validate required fields
        if not all(k in data for k in ['client_id', 'features', 'labels']):
            return jsonify({
                "success": False,
                "error": "Missing required fields: client_id, features, labels"
            }), 400
        
        # Convert to numpy arrays
        features = np.array(data['features'])
        labels = np.array(data['labels'])
        client_id = data['client_id']
        metadata = data.get('metadata', {})
        
        # Ingest data
        result = data_manager.ingest_client_data(
            client_id=client_id,
            features=features,
            labels=labels,
            metadata=metadata
        )
        
        return jsonify({
            "success": True,
            "message": f"Data received from {client_id}",
            "data": result
        })
    
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/training/run-round', methods=['POST'])
def run_training_round():
    """
    TRAINING ORCHESTRATION - Execute federated learning round
    
    POST body:
    {
        "selected_clients": ["hospital_a", "hospital_b"],
        "epochs": 5,
        "learning_rate": 0.01,
        "use_differential_privacy": true,
        "epsilon_per_round": 0.1
    }
    """
    global trainer
    
    try:
        data = request.get_json()
        
        # Get parameters
        selected_clients = data.get('selected_clients', [])
        epochs = data.get('epochs', 5)
        learning_rate = data.get('learning_rate', 0.01)
        use_dp = data.get('use_differential_privacy', True)
        epsilon_per_round = data.get('epsilon_per_round', 0.1)
        
        if not selected_clients:
            return jsonify({
                "success": False,
                "error": "No clients selected"
            }), 400
        
        # Initialize trainer if needed
        if trainer is None:
            trainer = FederatedTrainer(
                data_manager=data_manager,
                model_registry=registry,
                use_differential_privacy=use_dp,
                epsilon=1.0,
                epsilon_per_round=epsilon_per_round
            )
        
        # Run training round
        result = trainer.run_training_round(
            selected_clients=selected_clients,
            epochs=epochs,
            learning_rate=learning_rate
        )
        
        return jsonify({
            "success": True,
            "message": f"Training round {result.round_number} completed",
            "data": {
                "round_number": result.round_number,
                "selected_clients": result.selected_clients,
                "loss_before": result.global_loss_before,
                "loss_after": result.global_loss_after,
                "mae_before": result.global_mae_before,
                "mae_after": result.global_mae_after,
                "loss_improvement": result.global_loss_before - result.global_loss_after,
                "mae_improvement": result.global_mae_before - result.global_mae_after,
                "dp_applied": result.dp_applied,
                "privacy_budget_remaining": result.privacy_budget_remaining
            }
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/client/list', methods=['GET'])
def list_clients():
    """Get list of all clients with submitted data"""
    try:
        client_ids = data_manager.get_all_client_ids()
        stats = data_manager.get_aggregated_stats()
        
        return jsonify({
            "success": True,
            "data": {
                "client_ids": client_ids,
                "stats": stats
            }
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/privacy/stats', methods=['GET'])
def get_privacy_stats():
    """Get differential privacy budget statistics"""
    try:
        if trainer and trainer.dp:
            stats = trainer.dp.get_privacy_stats()
            return jsonify({
                "success": True,
                "data": stats
            })
        else:
            return jsonify({
                "success": True,
                "data": {
                    "message": "Differential privacy not enabled"
                }
            })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# ============================================================================
# TRAINING SIMULATION ENDPOINTS
# ============================================================================

@app.route('/api/simulation/run', methods=['POST'])
def run_simulation():
    """
    Start a training simulation with multiple rounds
    
    POST body:
    {
        "num_rounds": 3,
        "clients_per_round": 3,
        "epochs": 10,
        "learning_rate": 0.01,
        "use_dp": true
    }
    """
    global simulation_running, simulator, simulation_thread, simulation_history
    
    if simulation_running:
        return jsonify({
            "success": False,
            "error": "Simulation already running"
        }), 400
    
    try:
        params = request.get_json() or {}
        
        # Extract parameters
        num_rounds = params.get('num_rounds', 3)
        clients_per_round = params.get('clients_per_round', 3)
        epochs = params.get('epochs', 10)
        learning_rate = params.get('learning_rate', 0.01)
        use_dp = params.get('use_dp', True)
        epsilon = params.get('epsilon', 2.0)
        
        # Create simulator
        simulator = TrainingSimulator(
            data_manager=data_manager,
            model_registry=registry,
            tenant_manager=tenant_manager,
            use_dp=use_dp,
            epsilon=epsilon
        )
        
        # Run simulation in background thread
        def run_simulation_thread():
            global simulation_running, simulation_updates_queue
            simulation_running = True
            
            try:
                for update in simulator.simulate_rounds(
                    num_rounds=num_rounds,
                    clients_per_round=clients_per_round,
                    epochs=epochs,
                    learning_rate=learning_rate
                ):
                    simulation_updates_queue.put(update)
                    
                    # Store completed rounds in history
                    if update["type"] == "round_complete":
                        simulation_history.append(update)
                
                # End of simulation marker
                simulation_updates_queue.put({"type": "end"})
                
            except Exception as e:
                simulation_updates_queue.put({
                    "type": "error",
                    "message": str(e),
                    "timestamp": json.dumps({"isoformat": lambda: ""})
                })
            finally:
                simulation_running = False
        
        simulation_thread = threading.Thread(target=run_simulation_thread, daemon=True)
        simulation_thread.start()
        
        return jsonify({
            "success": True,
            "message": "Simulation started",
            "params": {
                "num_rounds": num_rounds,
                "clients_per_round": clients_per_round,
                "epochs": epochs,
                "learning_rate": learning_rate,
                "use_dp": use_dp
            }
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/api/simulation/stream', methods=['GET'])
def simulation_stream():
    """Server-Sent Events stream for real-time simulation updates"""
    
    def generate():
        """Generator function for SSE"""
        # Send initial connection message
        yield f"data: {json.dumps({'type': 'connected', 'message': 'Stream connected'})}\n\n"
        
        while True:
            try:
                # Get update from queue with timeout
                update = simulation_updates_queue.get(timeout=1)
                
                # Send update to client
                yield f"data: {json.dumps(update)}\n\n"
                
                # Check for end marker
                if update.get("type") == "end":
                    break
                    
            except queue.Empty:
                # Send heartbeat to keep connection alive
                yield f"data: {json.dumps({'type': 'heartbeat'})}\n\n"
                
                # Check if simulation is still running
                if not simulation_running and simulation_updates_queue.empty():
                    break
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no'
        }
    )


@app.route('/api/simulation/status', methods=['GET'])
def simulation_status():
    """Get current simulation status"""
    return jsonify({
        "success": True,
        "data": {
            "running": simulation_running,
            "completed_rounds": len(simulation_history)
        }
    })


@app.route('/api/simulation/history', methods=['GET'])
def simulation_history_endpoint():
    """Get completed simulation rounds"""
    return jsonify({
        "success": True,
        "data": simulation_history
    })


@app.route('/api/simulation/clear', methods=['POST'])
def clear_simulation():
    """Clear simulation history"""
    global simulation_history
    simulation_history = []
    return jsonify({
        "success": True,
        "message": "Simulation history cleared"
    })


if __name__ == '__main__':
    print("=" * 60)
    print("Federated Learning Analytics API Server")
    print("=" * 60)
    print("\nAnalytics Endpoints:")
    print("  GET  /api/performance          - Performance over rounds")
    print("  GET  /api/improvement-summary  - Improvement statistics")
    print("  GET  /api/tenant-stats         - Tenant contributions")
    print("  GET  /api/round-contributions  - Round-by-round data")
    print("  GET  /api/tenants              - Tenant information")
    print("  GET  /api/models               - Model registry")
    print("  GET  /api/health               - Health check")
    print("\nTraining Endpoints:")
    print("  POST /api/client/submit-data   - Submit client training data")
    print("  POST /api/training/run-round   - Execute FL round with DP")
    print("  GET  /api/client/list          - List clients with data")
    print("  GET  /api/privacy/stats        - Privacy budget statistics")
    print("\nSimulation Endpoints (NEW - WITH ORCHESTRATOR):")
    print("  POST /api/simulation/run       - Start multi-round simulation")
    print("  GET  /api/simulation/stream    - Real-time updates (SSE)")
    print("  GET  /api/simulation/status    - Current simulation status")
    print("  GET  /api/simulation/history   - Completed rounds history")
    print("  POST /api/simulation/clear     - Clear simulation history")
    print("\nFrontend Pages:")
    print("  GET  /                         - Main dashboard")
    print("  GET  /analytics                - Analytics page")
    print("  GET  /training                 - Training simulation (NEW)")
    print("\nServer starting on http://localhost:8001")
    print("=" * 60 + "\n")
    
    app.run(host='0.0.0.0', port=8001, debug=True)
