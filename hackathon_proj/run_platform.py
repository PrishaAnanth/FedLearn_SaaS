#!/usr/bin/env python3
"""
Federated Learning SaaS Platform - Integrated Server
Serves both the API backend and frontend dashboard
"""

import subprocess
import sys
import time
import webbrowser
from pathlib import Path

def main():
    # Get the project root directory
    project_root = Path(__file__).parent.resolve()
    backend_dir = project_root / 'backend'
    
    print("\n" + "=" * 70)
    print("FEDERATED LEARNING SAAS PLATFORM - SERVER STARTUP")
    print("=" * 70)
    
    # Verify Python environment
    print("\n[1/3] Checking Python environment...")
    try:
        import flask
        print("  ✓ Flask installed")
        import flask_cors
        print("  ✓ Flask-CORS installed")
        import numpy
        print("  ✓ NumPy installed")
    except ImportError as e:
        print(f"  ✗ Missing dependency: {e}")
        print("  Install with: pip install Flask Flask-CORS numpy")
        return False
    
    # Verify backend files
    print("\n[2/3] Checking backend files...")
    api_file = backend_dir / 'api_server.py'
    if not api_file.exists():
        print(f"  ✗ api_server.py not found at {api_file}")
        return False
    print(f"  ✓ api_server.py found")
    
    # Verify frontend files
    print("\n[3/3] Checking frontend files...")
    frontend_files = ['index.html', 'fl_analytics.html', 'charts.js', 'app.js', 'styles.css']
    frontend_dir = project_root / 'frontend'
    for fname in frontend_files:
        fpath = frontend_dir / fname
        if fpath.exists():
            print(f"  ✓ {fname}")
        else:
            print(f"  ✗ {fname} not found")
    
    print("\n" + "=" * 70)
    print("STARTING SERVER")
    print("=" * 70)
    
    # Populate sample data if needed
    print("\n[4/4] Checking for sample training data...")
    try:
        import os
        os.chdir(project_root)  # Change to project root for relative imports
        sys.path.insert(0, str(project_root / 'saas'))
        
        from client_data_handler import ClientDataManager
        data_mgr = ClientDataManager()
        
        if len(data_mgr.client_datasets) == 0:
            print("  ℹ️  No client data found. Populating with sample data...")
            from saas.populate_sample_data import populate_sample_data
            populate_sample_data()
            print("  ✓ Sample data populated (7 clients)")
        else:
            print(f"  ✓ Found {len(data_mgr.client_datasets)} clients with training data")
    except Exception as e:
        print(f"  ⚠️  Could not check/populate sample data: {e}")
        print("  You can manually run: python saas/populate_sample_data.py")
    
    print("\n✓ Server will listen on: http://localhost:8001")
    print("✓ API Endpoints: http://localhost:8001/api/*")
    print("✓ Dashboard: http://localhost:8001/")
    print("✓ Analytics: http://localhost:8001/analytics")
    print("✓ Training Simulator: http://localhost:8001/training")
    print("\nPress Ctrl+C to stop the server...\n")
    
    # Start the API server
    try:
        import os
        os.chdir(project_root)  # Change to project root for relative imports
        
        # Import and run the Flask app
        from backend.api_server import app
        
        # Open browser after a short delay
        def open_browser():
            time.sleep(2)
            try:
                webbrowser.open('http://localhost:8001/')
                print("\n[Browser] Dashboard opened automatically")
            except Exception as e:
                print(f"\n[Browser] Could not open: {e}")
                print("         Manually navigate to: http://localhost:8001/")
        
        import threading
        browser_thread = threading.Thread(target=open_browser, daemon=True)
        browser_thread.start()
        
        # Run the Flask app
        app.run(host='0.0.0.0', port=8001, debug=False, use_reloader=False)
        
    except KeyboardInterrupt:
        print("\n\n✓ Server stopped")
        return True
    except Exception as e:
        print(f"\n✗ Error starting server: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
