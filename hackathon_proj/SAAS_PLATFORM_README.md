# Federated Learning SaaS Platform - MVP

Complete multi-tenant federated learning platform with navigation, analytics, and management capabilities.

## 🚀 Platform Overview

Your SaaS platform integrates backend and frontend into a cohesive system with:

- **Unified Navigation**: Sidebar-based navigation between all platform features
- **Dashboard Overview**: Real-time stats and quick actions
- **Analytics View**: Embedded charts showing MAE/Loss trends and tenant participation
- **Tenant Management**: Visual tenant cards with impact ratings and statistics
- **FL Orchestration**: Training round configuration and tenant selection controls
- **Model Registry**: Complete version history with improvement tracking
- **Security Settings**: Differential privacy and secure aggregation overview

## 📁 Architecture

```
frontend/
  ├── index.html          # Main SaaS platform with navigation
  ├── platform.js         # Dynamic view loading and API integration
  ├── fl_analytics.html   # Analytics dashboard (embedded as iframe)
  └── charts.js           # Chart.js visualizations

backend/
  ├── api_server.py       # Flask API with 7 endpoints
  └── generate_demo_data.py

saas/
  ├── orchestrator.py     # Explainable tenant selection
  ├── model_registry.py   # Model versioning and analytics
  ├── tenant_manager.py   # Tenant lifecycle management
  ├── auth.py             # Authentication
  └── secure_updates.py   # Differential privacy
```

## 🎯 Platform Features

### 1. Dashboard (Home View)
- **Welcome Section**: Quick action buttons for common tasks
- **Live Stats**: 4 KPI cards showing:
  - Total training rounds
  - Current model performance (MAE)
  - Total improvement percentage
  - Active tenant count
- **Auto-refresh**: Updates every 10 seconds

### 2. Analytics View
- **Embedded Dashboard**: Full analytics from fl_analytics.html
- **MAE & Loss Chart**: Line chart tracking performance over rounds
- **Tenant Participation**: Bar chart with color-coded impact levels
- **Real-time Updates**: 5-second refresh interval

### 3. Tenant Management
- **Tenant Cards**: Visual cards for each tenant showing:
  - Organization name with icon
  - Impact level badge (High/Medium/Low)
  - Rounds contributed
  - Success rate percentage
  - Average MAE and Loss improvements
- **Summary Banner**: Platform-wide tenant statistics
- **Color Coding**:
  - 🟢 High Impact: ≥80% success rate
  - 🔵 Medium Impact: 50-80% success rate
  - 🟡 Low Impact: <50% success rate

### 4. FL Orchestration
- **Training Configuration**:
  - Number of tenants per round selector
  - Selection strategy dropdown (Explainable/Random/Top Performers)
  - MAE target setting
- **Explainable Selection Features**:
  ✓ Fairness prioritization
  ✓ Rotation prevention
  ✓ Availability checking
  ✓ Performance weighting
  ✓ Data quality consideration
  ✓ Diversity maximization
  ✓ Decision logging with reasons

### 5. Model Registry
- **Version Table**: Complete history of all model versions showing:
  - Version ID and round number
  - Timestamp
  - MAE and Loss metrics
  - Improvement percentages (color-coded)
  - Status badges (Improved/Degraded/Stable)
- **Latest First**: Reverse chronological ordering

### 6. Security View
- **4 Security Cards**:
  - 🔒 Differential Privacy (epsilon budgets, noise injection)
  - 🔐 Secure Aggregation (homomorphic encryption, secret sharing)
  - 🛡️ Update Validation (signatures, checksums, Byzantine-robust)
  - 👤 Authentication & Access (API keys, RBAC, audit logs)

## 🔌 API Endpoints

Backend running on **http://localhost:8001/api**:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/performance` | GET | Performance metrics over all rounds |
| `/improvement-summary` | GET | Overall improvement statistics |
| `/tenant-stats` | GET | Original tenant contribution format |
| `/round-contributions` | GET | Round-by-round contribution data |
| `/tenants` | GET | **NEW** - Enhanced tenant information with impact levels |
| `/models` | GET | **NEW** - Model registry with version details |
| `/health` | GET | **UPDATED** - Health check with tenant count |

## 🎨 Navigation Structure

```
🔐 FedLearn SaaS
├── Main
│   ├── 📊 Dashboard (default view)
│   └── 📈 Analytics
├── Management
│   ├── 👥 Tenant Management
│   ├── ⚙️ FL Orchestration
│   └── 🧠 Model Registry
└── Security
    └── 🔒 Secure Updates
```

**System Status Panel** (sidebar bottom):
- API Server status (●Online/●Offline)
- Active Tenants count
- Total Rounds count

## 🚦 Getting Started

### 1. Start Backend API
```bash
C:/Users/Priyanga/OneDrive/Desktop/hackathon_proj/.venv/Scripts/python.exe backend/api_server.py
```

### 2. Open Platform
Open `frontend/index.html` in your browser

### 3. Navigate Features
- Click sidebar items to switch between views
- Dashboard auto-refreshes every 10 seconds
- Analytics embedded with 5-second refresh
- Use 🔄 Refresh button for manual updates

## 📊 Current Data

**Demo Data Generated:**
- 10 federated learning rounds
- 10 active tenants (hospital_a through clinic_2)
- 51% loss improvement
- 55% MAE improvement
- 90% success rate (9/10 rounds improved)

## 🔑 Key Integrations

### Backend → Frontend Flow
1. **Platform.js** fetches from API endpoints
2. **Dynamic Views** load tenant/model data on demand
3. **Dashboard Stats** auto-update from `/improvement-summary` and `/health`
4. **Sidebar Status** reflects real-time API health
5. **Analytics iframe** embedded for seamless chart viewing

### Frontend Components
- **index.html**: Platform shell with navigation
- **platform.js**: View controller and API client
- **fl_analytics.html**: Analytics dashboard (iframe)
- **charts.js**: Chart.js implementations

## 🎯 MVP Capabilities

✅ **Multi-View Navigation** - 6 distinct views with unified UX
✅ **Real-Time Data** - Auto-refreshing stats and charts
✅ **Tenant Management** - Visual tenant cards with impact metrics
✅ **Orchestration Controls** - Training round configuration UI
✅ **Model Versioning** - Complete version history table
✅ **Security Overview** - Platform security features display
✅ **Backend Integration** - 7 REST API endpoints
✅ **Responsive Design** - Dark theme with smooth transitions
✅ **Health Monitoring** - Live API status indicators

## 🔄 Auto-Refresh Intervals

- **Dashboard Stats**: 10 seconds
- **Sidebar Status**: 10 seconds
- **Analytics Charts** (embedded): 5 seconds

## 🎨 Design System

**Colors:**
- Primary: `#00d4ff` (Cyan)
- Success: `#4ade80` (Green)
- Warning: `#eab308` (Yellow)
- Error: `#ef4444` (Red)
- Background: `#0f0f1e → #1a1a2e` (Gradient)

**Typography:**
- System fonts: `-apple-system, BlinkMacSystemFont, 'Segoe UI'`
- Monospace: For version IDs and technical data

## 📝 Next Steps for Production

1. **Authentication**: Implement auth.py for real user login
2. **Tenant CRUD**: Add create/edit/delete tenant operations
3. **Live Training**: Connect orchestration UI to orchestrator.py
4. **WebSocket**: Real-time updates instead of polling
5. **Audit Logs**: Track all user actions
6. **Data Persistence**: Move from JSON to database
7. **API Protection**: Rate limiting and authentication
8. **Error Handling**: User-friendly error messages

---

**Platform Status**: ✅ Fully Integrated and Running
**Backend**: http://localhost:8001
**Frontend**: frontend/index.html
**Tenants**: 10 active
**Rounds**: 10 completed
