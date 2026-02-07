// ============================================================================
// FEDERATED LEARNING SAAS PLATFORM - MAIN CONTROLLER
// ============================================================================

// Use the same origin as the page for API calls (works with relative URLs)
const API_BASE_URL = `${window.location.origin}/api`;

// View switching with navigation highlight
function switchView(viewName) {
    // Hide all views
    document.querySelectorAll('.view-container').forEach(v => v.classList.remove('active'));
    
    // Show selected view
    document.getElementById(`view-${viewName}`).classList.add('active');
    
    // Update nav items
    document.querySelectorAll('.nav-item').forEach(item => item.classList.remove('active'));
    event.target.closest('.nav-item').classList.add('active');
    
    // Update header
    const titles = {
        'dashboard': ['Dashboard Overview', 'Welcome to your Federated Learning platform'],
        'analytics': ['Analytics Dashboard', 'Real-time performance metrics and insights'],
        'tenants': ['Tenant Management', 'Manage participating healthcare organizations'],
        'orchestration': ['FL Orchestration', 'Control federated learning rounds and selection'],
        'models': ['Model Registry', 'Track model versions and improvements'],
        'security': ['Secure Updates', 'Differential privacy and secure aggregation']
    };
    
    if (titles[viewName]) {
        document.getElementById('view-title').textContent = titles[viewName][0];
        document.getElementById('view-subtitle').textContent = titles[viewName][1];
    }
    
    // Load dynamic content for specific views
    if (viewName === 'tenants' && !window.tenantsLoaded) {
        loadTenantManagement();
        window.tenantsLoaded = true;
    } else if (viewName === 'orchestration' && !window.orchestrationLoaded) {
        loadOrchestration();
        window.orchestrationLoaded = true;
    } else if (viewName === 'models' && !window.modelsLoaded) {
        loadModelRegistry();
        window.modelsLoaded = true;
    } else if (viewName === 'security' && !window.securityLoaded) {
        loadSecurity();
        window.securityLoaded = true;
    }
}

// Refresh all data
async function refreshData() {
    await Promise.all([
        updateDashboardStats(),
        updateSidebarStatus()
    ]);
    
    // Also refresh active view if it has refresh capability
    const activeView = document.querySelector('.view-container.active');
    if (activeView && activeView.id === 'view-tenants' && window.tenantsLoaded) {
        loadTenantManagement();
    } else if (activeView && activeView.id === 'view-models' && window.modelsLoaded) {
        loadModelRegistry();
    }
}

// Update dashboard statistics
async function updateDashboardStats() {
    try {
        const [summaryRes, healthRes] = await Promise.all([
            fetch(`${API_BASE_URL}/improvement-summary`),
            fetch(`${API_BASE_URL}/health`)
        ]);

        const summary = await summaryRes.json();
        const health = await healthRes.json();

        if (summary.success) {
            const data = summary.data;
            document.getElementById('dash-total-rounds').textContent = data.total_rounds || 0;
            document.getElementById('dash-current-mae').textContent = data.final_mae ? data.final_mae.toFixed(4) : '--';
            document.getElementById('dash-improvement').textContent = data.total_mae_improvement_pct ? `${data.total_mae_improvement_pct.toFixed(1)}%` : '--';
            
            const maeTrend = document.getElementById('dash-mae-trend');
            if (data.total_mae_improvement_pct > 0) {
                maeTrend.innerHTML = '<span>↓</span><span>Improved by ' + data.total_mae_improvement_pct.toFixed(1) + '%</span>';
                maeTrend.className = 'stat-change';
            }
        }

        if (health.success) {
            document.getElementById('dash-active-tenants').textContent = health.total_tenants || 0;
        }
    } catch (error) {
        console.error('Failed to update dashboard stats:', error);
    }
}

// Update sidebar status
async function updateSidebarStatus() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const result = await response.json();

        if (result.success) {
            document.getElementById('api-status').textContent = '● Online';
            document.getElementById('api-status').style.color = '#4ade80';
            document.getElementById('sidebar-tenants').textContent = result.total_tenants || 0;
            document.getElementById('sidebar-rounds').textContent = result.total_rounds || 0;
        } else {
            document.getElementById('api-status').textContent = '● Offline';
            document.getElementById('api-status').style.color = '#ff6b6b';
        }
    } catch (error) {
        document.getElementById('api-status').textContent = '● Error';
        document.getElementById('api-status').style.color = '#ff6b6b';
    }
}

// ============================================================================
// TENANT MANAGEMENT VIEW
// ============================================================================

async function loadTenantManagement() {
    const container = document.getElementById('tenant-content');
    container.innerHTML = '<div class="loading"><div class="spinner"></div><p>Loading tenants...</p></div>';
    
    try {
        const response = await fetch(`${API_BASE_URL}/tenants`);
        const result = await response.json();
        
        if (result.success && result.data.length > 0) {
            const tenants = result.data;
            
            // Sort by participation
            tenants.sort((a, b) => b.rounds_contributed - a.rounds_contributed);
            
            let html = `
                <style>
                    .tenant-grid {
                        display: grid;
                        grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
                        gap: 20px;
                    }
                    .tenant-card {
                        background: rgba(30, 30, 50, 0.8);
                        border: 1px solid rgba(255, 255, 255, 0.1);
                        border-radius: 12px;
                        padding: 20px;
                        transition: all 0.3s;
                    }
                    .tenant-card:hover {
                        transform: translateY(-4px);
                        box-shadow: 0 8px 20px rgba(0, 212, 255, 0.15);
                        border-color: rgba(0, 212, 255, 0.3);
                    }
                    .tenant-header {
                        display: flex;
                        justify-content: space-between;
                        align-items: flex-start;
                        margin-bottom: 15px;
                    }
                    .tenant-name {
                        font-size: 16px;
                        font-weight: 600;
                        color: #fff;
                        margin-bottom: 4px;
                    }
                    .tenant-id {
                        font-size: 11px;
                        color: #666;
                        font-family: monospace;
                    }
                    .tenant-badge {
                        padding: 4px 10px;
                        border-radius: 12px;
                        font-size: 11px;
                        font-weight: 600;
                        text-transform: uppercase;
                    }
                    .badge-high {
                        background: rgba(74, 222, 128, 0.2);
                        color: #4ade80;
                        border: 1px solid #4ade80;
                    }
                    .badge-medium {
                        background: rgba(0, 212, 255, 0.2);
                        color: #00d4ff;
                        border: 1px solid #00d4ff;
                    }
                    .badge-low {
                        background: rgba(234, 179, 8, 0.2);
                        color: #eab308;
                        border: 1px solid #eab308;
                    }
                    .tenant-stats {
                        display: grid;
                        grid-template-columns: repeat(2, 1fr);
                        gap: 12px;
                        margin-top: 15px;
                    }
                    .tenant-stat {
                        background: rgba(255, 255, 255, 0.03);
                        padding: 10px;
                        border-radius: 6px;
                    }
                    .tenant-stat-label {
                        font-size: 11px;
                        color: #888;
                        margin-bottom: 4px;
                    }
                    .tenant-stat-value {
                        font-size: 18px;
                        font-weight: 700;
                        color: #00d4ff;
                    }
                    .summary-banner {
                        background: rgba(0, 212, 255, 0.1);
                        border: 1px solid rgba(0, 212, 255, 0.3);
                        border-radius: 12px;
                        padding: 20px;
                        margin-bottom: 25px;
                        display: flex;
                        gap: 30px;
                        align-items: center;
                    }
                    .summary-item {
                        flex: 1;
                        text-align: center;
                    }
                    .summary-value {
                        font-size: 32px;
                        font-weight: 700;
                        color: #00d4ff;
                        margin-bottom: 5px;
                    }
                    .summary-label {
                        font-size: 12px;
                        color: #888;
                    }
                </style>
                
                <div class="summary-banner">
                    <div class="summary-item">
                        <div class="summary-value">${tenants.length}</div>
                        <div class="summary-label">Total Tenants</div>
                    </div>
                    <div class="summary-item">
                        <div class="summary-value">${tenants.filter(t => t.status === 'active').length}</div>
                        <div class="summary-label">Active Contributors</div>
                    </div>
                    <div class="summary-item">
                        <div class="summary-value">${tenants.filter(t => t.impact === 'high').length}</div>
                        <div class="summary-label">High Impact</div>
                    </div>
                    <div class="summary-item">
                        <div class="summary-value">${(tenants.reduce((sum, t) => sum + (t.improvement_rate || 0), 0) / tenants.length * 100).toFixed(0)}%</div>
                        <div class="summary-label">Avg Success Rate</div>
                    </div>
                </div>
                
                <div class="tenant-grid">
            `;
            
            tenants.forEach(tenant => {
                const badgeClass = tenant.impact === 'high' ? 'badge-high' : tenant.impact === 'medium' ? 'badge-medium' : 'badge-low';
                const badgeText = tenant.impact.toUpperCase() + ' IMPACT';
                
                html += `
                    <div class="tenant-card">
                        <div class="tenant-header">
                            <div>
                                <div class="tenant-name">🏥 ${tenant.tenant_id.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ')}</div>
                                <div class="tenant-id">${tenant.tenant_id}</div>
                            </div>
                            <div class="tenant-badge ${badgeClass}">${badgeText}</div>
                        </div>
                        <div class="tenant-stats">
                            <div class="tenant-stat">
                                <div class="tenant-stat-label">Rounds</div>
                                <div class="tenant-stat-value">${tenant.rounds_contributed}</div>
                            </div>
                            <div class="tenant-stat">
                                <div class="tenant-stat-label">Success Rate</div>
                                <div class="tenant-stat-value">${(tenant.improvement_rate * 100).toFixed(0)}%</div>
                            </div>
                            <div class="tenant-stat">
                                <div class="tenant-stat-label">Avg MAE Δ</div>
                                <div class="tenant-stat-value">${tenant.avg_mae_improvement_pct.toFixed(1)}%</div>
                            </div>
                            <div class="tenant-stat">
                                <div class="tenant-stat-label">Avg Loss Δ</div>
                                <div class="tenant-stat-value">${tenant.avg_loss_improvement_pct.toFixed(1)}%</div>
                            </div>
                        </div>
                    </div>
                `;
            });
            
            html += '</div>';
            container.innerHTML = html;
        } else {
            container.innerHTML = '<p style="text-align: center; padding: 40px; color: #888;">No tenants found</p>';
        }
    } catch (error) {
        container.innerHTML = `<p style="text-align: center; padding: 40px; color: #ff6b6b;">Error loading tenants: ${error.message}</p>`;
    }
}

// ============================================================================
// ORCHESTRATION VIEW
// ============================================================================

async function loadOrchestration() {
    const container = document.getElementById('orchestration-content');
    container.innerHTML = `
        <style>
            .orchestration-panel {
                background: rgba(30, 30, 50, 0.8);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 12px;
                padding: 30px;
                margin-bottom: 20px;
            }
            .panel-title {
                font-size: 18px;
                font-weight: 600;
                color: #fff;
                margin-bottom: 20px;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            .control-group {
                margin-bottom: 25px;
            }
            .control-label {
                font-size: 14px;
                color: #b0b0b0;
                margin-bottom: 10px;
                font-weight: 500;
            }
            .control-description {
                font-size: 12px;
                color: #666;
                margin-bottom: 15px;
            }
            .control-row {
                display: flex;
                gap: 15px;
                align-items: center;
            }
            .input-field {
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 8px;
                padding: 12px 15px;
                color: #fff;
                font-size: 14px;
                flex: 1;
            }
            .input-field:focus {
                outline: none;
                border-color: #00d4ff;
                background: rgba(0, 212, 255, 0.05);
            }
            .btn-start {
                background: linear-gradient(135deg, #4ade80 0%, #22c55e 100%);
                color: #fff;
                padding: 12px 30px;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.2s;
            }
            .btn-start:hover {
                transform: translateY(-2px);
                box-shadow: 0 4px 12px rgba(74, 222, 128, 0.3);
            }
            .info-box {
                background: rgba(0, 212, 255, 0.05);
                border: 1px solid rgba(0, 212, 255, 0.3);
                border-radius: 8px;
                padding: 15px;
                margin-top: 20px;
            }
            .info-box h4 {
                color: #00d4ff;
                font-size: 13px;
                margin-bottom: 10px;
                font-weight: 600;
            }
            .info-box ul {
                list-style: none;
                padding: 0;
            }
            .info-box li {
                font-size: 12px;
                color: #888;
                margin-bottom: 6px;
                padding-left: 20px;
                position: relative;
            }
            .info-box li:before {
                content: "✓";
                position: absolute;
                left: 0;
                color: #4ade80;
                font-weight: 600;
            }
        </style>
        
        <div class="orchestration-panel">
            <div class="panel-title">
                <span>⚡</span>
                <span>Federated Learning Round Configuration</span>
            </div>
            
            <div class="control-group">
                <div class="control-label">Number of Tenants per Round</div>
                <div class="control-description">Select how many tenants should participate in each training round</div>
                <div class="control-row">
                    <input type="number" class="input-field" value="3" min="1" max="10" id="tenant-count">
                    <span style="color: #666; font-size: 13px;">tenants</span>
                </div>
            </div>
            
            <div class="control-group">
                <div class="control-label">Selection Strategy</div>
                <div class="control-description">Algorithm used for tenant selection</div>
                <div class="control-row">
                    <select class="input-field" id="selection-strategy">
                        <option value="explainable">Explainable Selection (Fairness + Rotation)</option>
                        <option value="random">Random Selection</option>
                        <option value="top_performers">Top Performers Only</option>
                    </select>
                </div>
            </div>
            
            <div class="control-group">
                <div class="control-label">Expected MAE Target</div>
                <div class="control-description">Target MAE for this round (optional)</div>
                <div class="control-row">
                    <input type="number" class="input-field" value="0.25" step="0.01" id="mae-target">
                </div>
            </div>
            
            <button class="btn-start" onclick="alert('Training round simulation - connects to your orchestrator.py backend')">
                🚀 Start Training Round
            </button>
            
            <div class="info-box">
                <h4>Explainable Tenant Selection Features:</h4>
                <ul>
                    <li>Fairness prioritization for less-selected tenants</li>
                    <li>Rotation prevention (skip recently selected)</li>
                    <li>Availability checking (online status)</li>
                    <li>Performance-based weighting</li>
                    <li>Data quality consideration</li>
                    <li>Diversity maximization</li>
                    <li>Decision logging with reasons</li>
                </ul>
            </div>
        </div>
        
        <div class="orchestration-panel">
            <div class="panel-title">
                <span>📋</span>
                <span>Selection History & Metadata</span>
            </div>
            <p style="color: #888; font-size: 14px;">Tenant selection decisions and reasoning are logged to <code style="background: rgba(255,255,255,0.05); padding: 2px 6px; border-radius: 4px; color: #00d4ff;">saas/selection_metadata.json</code></p>
            <p style="color: #888; font-size: 14px; margin-top: 10px;">View detailed analytics using the <strong>Analytics</strong> tab to track fairness metrics, rotation patterns, and selection reasoning over time.</p>
        </div>
    `;
}

// ============================================================================
// MODEL REGISTRY VIEW
// ============================================================================

async function loadModelRegistry() {
    const container = document.getElementById('models-content');
    container.innerHTML = '<div class="loading"><div class="spinner"></div><p>Loading model registry...</p></div>';
    
    try {
        const response = await fetch(`${API_BASE_URL}/models`);
        const result = await response.json();
        
        if (result.success && result.data.length > 0) {
            const models = result.data;
            
            // Reverse to show latest first
            models.reverse();
            
            let html = `
                <style>
                    .models-table {
                        background: rgba(30, 30, 50, 0.8);
                        border: 1px solid rgba(255, 255, 255, 0.1);
                        border-radius: 12px;
                        overflow: hidden;
                    }
                    .table-header {
                        display: grid;
                        grid-template-columns: 100px 80px 180px 100px 100px 120px 120px 100px;
                        padding: 15px 20px;
                        background: rgba(0, 212, 255, 0.05);
                        border-bottom: 1px solid rgba(255, 255, 255, 0.1);
                        font-size: 11px;
                        font-weight: 600;
                        color: #666;
                        text-transform: uppercase;
                    }
                    .table-row {
                        display: grid;
                        grid-template-columns: 100px 80px 180px 100px 100px 120px 120px 100px;
                        padding: 15px 20px;
                        border-bottom: 1px solid rgba(255, 255, 255, 0.05);
                        transition: background 0.2s;
                        font-size: 13px;
                    }
                    .table-row:hover {
                        background: rgba(0, 212, 255, 0.05);
                    }
                    .table-row:last-child {
                        border-bottom: none;
                    }
                    .status-pill {
                        display: inline-block;
                        padding: 4px 10px;
                        border-radius: 12px;
                        font-size: 11px;
                        font-weight: 600;
                    }
                    .status-improved {
                        background: rgba(74, 222, 128, 0.2);
                        color: #4ade80;
                    }
                    .status-degraded {
                        background: rgba(239, 68, 68, 0.2);
                        color: #ef4444;
                    }
                    .status-stable {
                        background: rgba(156, 163, 175, 0.2);
                        color: #9ca3af;
                    }
                    .metric-value {
                        font-family: monospace;
                        color: #00d4ff;
                    }
                    .improvement-positive {
                        color: #4ade80;
                    }
                    .improvement-negative {
                        color: #ef4444;
                    }
                </style>
                
                <div class="models-table">
                    <div class="table-header">
                        <div>Version</div>
                        <div>Round</div>
                        <div>Timestamp</div>
                        <div>MAE</div>
                        <div>Loss</div>
                        <div>MAE Change</div>
                        <div>Loss Change</div>
                        <div>Status</div>
                    </div>
            `;
            
            models.forEach(model => {
                const statusClass = model.status === 'improved' ? 'status-improved' : model.status === 'degraded' ? 'status-degraded' : 'status-stable';
                const maeChangeClass = model.mae_improvement_pct > 0 ? 'improvement-positive' : model.mae_improvement_pct < 0 ? 'improvement-negative' : '';
                const lossChangeClass = model.loss_improvement_pct > 0 ? 'improvement-positive' : model.loss_improvement_pct < 0 ? 'improvement-negative' : '';
                const maeArrow = model.mae_improvement_pct > 0 ? '↓' : model.mae_improvement_pct < 0 ? '↑' : '→';
                const lossArrow = model.loss_improvement_pct > 0 ? '↓' : model.loss_improvement_pct < 0 ? '↑' : '→';
                
                const timestamp = new Date(model.timestamp).toLocaleString();
                
                html += `
                    <div class="table-row">
                        <div><strong>${model.version}</strong></div>
                        <div>${model.round_number}</div>
                        <div style="color: #888; font-size: 11px;">${timestamp}</div>
                        <div class="metric-value">${model.mae.toFixed(4)}</div>
                        <div class="metric-value">${model.loss.toFixed(4)}</div>
                        <div class="${maeChangeClass}">${maeArrow} ${Math.abs(model.mae_improvement_pct).toFixed(1)}%</div>
                        <div class="${lossChangeClass}">${lossArrow} ${Math.abs(model.loss_improvement_pct).toFixed(1)}%</div>
                        <div><span class="status-pill ${statusClass}">${model.status.toUpperCase()}</span></div>
                    </div>
                `;
            });
            
            html += '</div>';
            container.innerHTML = html;
        } else {
            container.innerHTML = '<p style="text-align: center; padding: 40px; color: #888;">No models in registry</p>';
        }
    } catch (error) {
        container.innerHTML = `<p style="text-align: center; padding: 40px; color: #ff6b6b;">Error loading models: ${error.message}</p>`;
    }
}

// ============================================================================
// SECURITY VIEW
// ============================================================================

function loadSecurity() {
    const container = document.getElementById('security-content');
    container.innerHTML = `
        <style>
            .security-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
                gap: 20px;
            }
            .security-card {
                background: rgba(30, 30, 50, 0.8);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 12px;
                padding: 25px;
            }
            .security-card h3 {
                font-size: 16px;
                color: #fff;
                margin-bottom: 15px;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            .security-card p {
                color: #888;
                font-size: 14px;
                line-height: 1.6;
                margin-bottom: 15px;
            }
            .feature-list {
                list-style: none;
                padding: 0;
            }
            .feature-list li {
                padding: 8px 0;
                border-bottom: 1px solid rgba(255, 255, 255, 0.05);
                font-size: 13px;
                color: #b0b0b0;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            .feature-list li:last-child {
                border-bottom: none;
            }
            .feature-status {
                width: 8px;
                height: 8px;
                border-radius: 50%;
                background: #4ade80;
            }
        </style>
        
        <div class="security-grid">
            <div class="security-card">
                <h3><span>🔒</span> Differential Privacy</h3>
                <p>Protect individual tenant data contributions through noise injection and privacy budgets.</p>
                <ul class="feature-list">
                    <li><span class="feature-status"></span> Epsilon budget tracking (ε = 1.0)</li>
                    <li><span class="feature-status"></span> Gradient clipping (norm ≤ 1.0)</li>
                    <li><span class="feature-status"></span> Gaussian noise addition</li>
                    <li><span class="feature-status"></span> Privacy accountant</li>
                </ul>
            </div>
            
            <div class="security-card">
                <h3><span>🔐</span> Secure Aggregation</h3>
                <p>Ensure individual model updates remain encrypted during federated aggregation.</p>
                <ul class="feature-list">
                    <li><span class="feature-status"></span> Homomorphic encryption</li>
                    <li><span class="feature-status"></span> Secret sharing protocols</li>
                    <li><span class="feature-status"></span> Secure multi-party computation</li>
                    <li><span class="feature-status"></span> Key management system</li>
                </ul>
            </div>
            
            <div class="security-card">
                <h3><span>🛡️</span> Update Validation</h3>
                <p>Verify model updates are authentic and haven't been tampered with.</p>
                <ul class="feature-list">
                    <li><span class="feature-status"></span> Digital signature verification</li>
                    <li><span class="feature-status"></span> Checksum validation</li>
                    <li><span class="feature-status"></span> Anomaly detection</li>
                    <li><span class="feature-status"></span> Byzantine-robust aggregation</li>
                </ul>
            </div>
            
            <div class="security-card">
                <h3><span>👤</span> Authentication & Access</h3>
                <p>Multi-tenant access control and authentication mechanisms.</p>
                <ul class="feature-list">
                    <li><span class="feature-status"></span> API key management</li>
                    <li><span class="feature-status"></span> Role-based access control (RBAC)</li>
                    <li><span class="feature-status"></span> Session management</li>
                    <li><span class="feature-status"></span> Audit logging</li>
                </ul>
            </div>
        </div>
    `;
}

// ============================================================================
// INITIALIZATION
// ============================================================================

window.addEventListener('DOMContentLoaded', () => {
    console.log('🚀 Federated Learning SaaS Platform initialized');
    
    // Initial data load
    updateDashboardStats();
    updateSidebarStatus();
    
    // Auto-refresh every 10 seconds
    setInterval(() => {
        updateDashboardStats();
        updateSidebarStatus();
    }, 10000);
});
