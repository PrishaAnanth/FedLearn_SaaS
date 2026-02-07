// filepath: c:\Users\Priyanga\OneDrive\Desktop\hackathon_proj\frontend\app.js

// Use the same origin as the page for API calls (works with relative URLs)
const API_BASE_URL = `${window.location.origin}/api`;
const REFRESH_INTERVAL = 10000; // 10 seconds
const REQUEST_TIMEOUT = 5000; // 5 seconds

/**
 * Fetch data from backend API with timeout handling
 */
async function fetchAPI(endpoint) {
    try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT);

        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            signal: controller.signal,
            headers: { 'Content-Type': 'application/json' }
        });

        clearTimeout(timeoutId);

        if (!response.ok) {
            throw new Error(`API Error: ${response.status}`);
        }

        return await response.json();
    } catch (error) {
        console.error(`Failed to fetch ${endpoint}:`, error);
        return null;
    }
}

/**
 * Update KPI cards with data
 */
function updateKPIs(data) {
    if (!data) return;

    // Update Accuracy
    if (data.accuracy !== undefined) {
        document.getElementById('accuracy').textContent = `${data.accuracy}%`;
        const accuracyTrend = data.accuracy_trend || 0;
        const trendEl = document.getElementById('accuracy-trend');
        trendEl.textContent = `↑ ${accuracyTrend}%`;
        trendEl.className = 'kpi-change' + (accuracyTrend < 0 ? ' negative' : '');
    }

    // Update Latency
    if (data.latency !== undefined) {
        document.getElementById('latency').textContent = `${data.latency}ms`;
        const latencyTrend = data.latency_trend || 0;
        const trendEl = document.getElementById('latency-trend');
        trendEl.textContent = `${latencyTrend > 0 ? '↑' : '↓'} ${Math.abs(latencyTrend)}%`;
        trendEl.className = 'kpi-change' + (latencyTrend > 0 ? ' negative' : '');
    }

    // Update Active Models
    if (data.active_models !== undefined) {
        document.getElementById('models').textContent = data.active_models;
        document.getElementById('models-trend').textContent = `+${data.models_added || 0} this week`;
    }

    // Update Uptime
    if (data.uptime !== undefined) {
        document.getElementById('uptime').textContent = `${data.uptime}%`;
    }
}

/**
 * Update machine health table
 */
function updateMachineHealth(machines) {
    const healthTable = document.getElementById('health-table');

    if (!machines || machines.length === 0) {
        healthTable.innerHTML = '<tr><td colspan="6" style="text-align: center; color: #999;">No machine data available</td></tr>';
        return;
    }

    const html = machines.map(machine => `
        <tr>
            <td><strong>${machine.machine_id || 'N/A'}</strong></td>
            <td>
                <span class="status-badge-inline ${getStatusClass(machine.status)}">
                    ${machine.status || 'Unknown'}
                </span>
            </td>
            <td>
                <div class="bar">
                    <div class="bar-fill" style="width: ${machine.cpu_usage || 0}%"></div>
                </div>
            </td>
            <td>${machine.memory_usage || 0}%</td>
            <td>
                <div class="bar">
                    <div class="bar-fill" style="width: ${machine.gpu_utilization || 0}%"></div>
                </div>
            </td>
            <td>${formatLastHeartbeat(machine.last_heartbeat)}</td>
        </tr>
    `).join('');

    healthTable.innerHTML = html;
}

/**
 * Update model improvements section
 */
function updateModelImprovements(models) {
    const container = document.getElementById('model-improvements');

    if (!models || models.length === 0) {
        container.innerHTML = '<p style="color: #999;">No model data available</p>';
        return;
    }

    const html = models.map(model => `
        <div style="margin-bottom: 20px;">
            <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                <span style="font-weight: 500;">${model.name || 'Unknown Model'}</span>
                <span style="color: #00d4ff;">${model.improvement || 0}% improvement</span>
            </div>
            <div class="bar">
                <div class="bar-fill" style="width: ${Math.min(model.improvement || 0, 100)}%"></div>
            </div>
            <div style="font-size: 11px; color: #999; margin-top: 4px;">
                Target: ${model.target || 0}%
            </div>
        </div>
    `).join('');

    container.innerHTML = html;
}

/**
 * Update alerts section
 */
function updateAlerts(alerts) {
    const container = document.getElementById('alerts-container');

    if (!alerts || alerts.length === 0) {
        container.innerHTML = '<div style="color: #999;">✓ No active alerts</div>';
        return;
    }

    const html = alerts.map(alert => {
        const isWarning = alert.severity === 'warning';
        const isCritical = alert.severity === 'critical';
        return `
            <div class="alert-item ${isWarning ? 'warning' : ''}">
                <strong>⚠ ${(alert.severity || 'INFO').toUpperCase()}:</strong> 
                ${alert.message || 'Unknown alert'}
            </div>
        `;
    }).join('');

    container.innerHTML = html;
}

/**
 * Update explainability section
 */
function updateExplainability(features) {
    const container = document.getElementById('explainability-container');

    if (!features || features.length === 0) {
        container.innerHTML = '<p style="color: #999;">No feature data available</p>';
        return;
    }

    const html = features.map(feature => `
        <div class="explainability-item">
            <div class="metric-name">${feature.name || 'Unknown Feature'}</div>
            <div style="display: flex; align-items: center; gap: 10px;">
                <div class="bar" style="flex: 1;">
                    <div class="bar-fill" style="width: ${Math.min(feature.value || 0, 100)}%"></div>
                </div>
                <span class="metric-value">${feature.value || 0}%</span>
            </div>
        </div>
    `).join('');

    container.innerHTML = html;
}

/**
 * Helper: Get status badge class
 */
function getStatusClass(status) {
    const statusMap = {
        'Healthy': 'status-healthy',
        'Warning': 'status-warning',
        'Critical': 'status-critical'
    };
    return statusMap[status] || 'status-healthy';
}

/**
 * Helper: Format last heartbeat time
 */
function formatLastHeartbeat(timestamp) {
    if (!timestamp) return 'N/A';

    const now = new Date();
    const lastHB = new Date(timestamp);
    const diffMs = now - lastHB;
    const diffSecs = Math.floor(diffMs / 1000);
    const diffMins = Math.floor(diffSecs / 60);
    const diffHours = Math.floor(diffMins / 60);

    if (diffSecs < 60) return `${diffSecs}s ago`;
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;

    return 'N/A';
}

/**
 * Main dashboard update function
 */
async function updateDashboard() {
    console.log('Updating dashboard...');

    // Fetch all data in parallel
    const [kpiData, machineData, modelData, alertData, featureData] = await Promise.all([
        fetchAPI('/kpis'),
        fetchAPI('/machines/health'),
        fetchAPI('/models/improvements'),
        fetchAPI('/alerts'),
        fetchAPI('/models/features')
    ]);

    // Update UI with fetched data
    if (kpiData) updateKPIs(kpiData);
    if (machineData) updateMachineHealth(machineData);
    if (modelData) updateModelImprovements(modelData);
    if (alertData) updateAlerts(alertData);
    if (featureData) updateExplainability(featureData);
}

/**
 * Initialize dashboard and set up auto-refresh
 */
function initDashboard() {
    console.log('Initializing dashboard...');

    // Initial load
    updateDashboard();

    // Auto-refresh every 10 seconds
    setInterval(updateDashboard, REFRESH_INTERVAL);

    // Optional: Log refresh rate
    console.log(`Dashboard will refresh every ${REFRESH_INTERVAL / 1000} seconds`);
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', initDashboard);

// Optional: Manual refresh trigger
window.refreshDashboard = updateDashboard;