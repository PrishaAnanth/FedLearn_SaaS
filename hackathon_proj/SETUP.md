# Federated Learning SaaS Platform - Setup Guide

## Quick Start

### Windows Users
Simply run the launcher script:
```bash
run_platform.bat
```

This will:
1. Activate the Python virtual environment
2. Start the API server on port 8001
3. Open the dashboard automatically in your browser

### All Users (Command Line)
```bash
python run_platform.py
```

## What Was Fixed

### Problem: "Tenant management and model registry failed to fetch"

The issue was that the frontend was trying to reach the API on `http://localhost:8001`, but:

1. **The API server wasn't running** - Frontend tries to fetch data, server not available → connection refused
2. **Frontend couldn't be accessed via HTTP** - If opened as file:// from filesystem, CORS requests to http://localhost:8001 would fail
3. **Hardcoded port numbers** - Different files used different ports (8000 vs 8001)

### Solutions Implemented

#### 1. **Combined Server** (api_server.py enhanced)
- Now serves both API endpoints AND frontend files from the same origin
- Eliminates CORS issues
- Single server to manage

#### 2. **Dynamic API URLs** (frontend JavaScript files)
- Changed from hardcoded `http://localhost:8001/api` 
- Now uses: `${window.location.origin}/api`
- Works regardless of how the page is accessed (http, https, localhost, IP address)

#### 3. **Unified Port Configuration**
- All frontend files now use the same API URL pattern
- No more port conflicts

## File Structure After Fix

```
Backend (Python Flask):
  backend/api_server.py
    - Serves API endpoints on /api/*
    - Serves frontend files on /
    - Both on http://localhost:8001

Frontend (HTML/CSS/JS):
  frontend/
    - index.html (main dashboard)
    - fl_analytics.html (analytics page)
    - charts.js (performance charts)
    - app.js (platform logic)
    - platform.js (platform interface)
    - styles.css (styling)
```

## Endpoints Available

### Frontend Pages
- `GET /` - Main dashboard (index.html)
- `GET /analytics` - Analytics page (fl_analytics.html)
- `GET /<filename>` - Static files (CSS, JS, etc.)

### API Endpoints
- `GET /api/performance` - Model performance metrics
- `GET /api/tenant-stats` - Tenant contribution statistics **[FIXED]**
- `GET /api/improvement-summary` - Overall improvement metrics
- `GET /api/round-contributions` - Round-by-round data
- `GET /api/health` - Server health check

## Error Diagnosis

If you still see errors in the browser console:

1. **Check Server Status**
   - Is `run_platform.py` or `run_platform.bat` running?
   - Server should print: "WARNING: This is a development server. Do not use it in production. Use a production WSGI server instead."

2. **Check Browser Console** (F12 → Console tab)
   - Look for messages starting with "✓" (success) or error messages
   - Error format: `Failed to update tenant chart: Error: HTTP 404: Not Found`

3. **Verify API Endpoints**
   - Open in browser: `http://localhost:8001/api/tenant-stats`
   - Should show JSON data, not an error

4. **Check Frontend Files**
   - Verify all files exist in `frontend/` directory
   - JavaScript console should log: `API Base URL: http://localhost:8001/api`

## Dependencies

Required Python packages:
```
Flask>=3.1.0
Flask-CORS>=6.0.0
NumPy>=1.20.0
```

Install with:
```bash
pip install Flask Flask-CORS numpy
```

## Features Now Working

✅ **Tenant Management Page**
- Loads list of contributing tenants
- Shows participation statistics
- Displays improvement rates

✅ **Model Registry**
- Fetches performance data
- Shows improvement summary
- Tracks model versions

✅ **Real-time Updates**
- Auto-refresh every 5 seconds
- Live status indicators
- Current performance metrics

## Architecture

```
User Browser
    ↓
http://localhost:8001
    ↓
    ├─→ Flask Server (api_server.py)
    │   ├─ Serves HTML/CSS/JS files
    │   ├─ Handles /api/* requests
    │   └─ Accesses backend modules
    │
    └─ Backend Modules
        ├─ model_registry.py (performance data)
        ├─ orchestrator.py (tenant management)
        ├─ federated_trainer.py (FL training)
        └─ differential_privacy.py (DP mechanism)
```

## Troubleshooting

### Port 8001 Already in Use
```bash
# Find process using port 8001
netstat -ano | findstr :8001

# Kill the process (replace PID with actual process ID)
taskkill /PID <PID> /F

# Then restart run_platform.bat
```

### Virtual Environment Issues
```bash
# Recreate virtual environment
rmdir /s .venv
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run_platform.py
```

### Module Import Errors
Make sure you're in the project root directory:
```bash
cd c:\Users\Priyanga\OneDrive\Desktop\hackathon_proj
python run_platform.py
```

## Next Steps

After the platform is running:
1. Open http://localhost:8001/ in your browser
2. Navigate to the analytics page to see tenant statistics
3. Submit client data via API endpoints
4. Run federated learning rounds with differential privacy

## Additional Resources

- [Differential Privacy Implementation](SECURE_UPDATES_VERIFICATION.md)
- [Federated Learning Overview](saas/)
- [Model Registry Documentation](saas/model_registry.py)
