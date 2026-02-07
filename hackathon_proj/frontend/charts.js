// FEDERATED LEARNING ANALYTICS CHARTS
// ============================================================================

// Use the same origin as the page for API calls (works with relative URLs)
const API_BASE_URL = `${window.location.origin}/api`;
const REFRESH_INTERVAL = 5000; // 5 seconds

console.log(`API Base URL: ${API_BASE_URL}`);

// Dark theme chart configuration
const darkThemeConfig = {
    responsive: true,
    maintainAspectRatio: true,
    plugins: {
        legend: {
            labels: {
                color: '#e0e0e0',
                font: {
                    size: 12,
                    family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
                }
            }
        },
        title: {
            color: '#ffffff',
            font: {
                size: 16,
                weight: '600',
                family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
            }
        },
        tooltip: {
            backgroundColor: 'rgba(30, 30, 50, 0.95)',
            titleColor: '#00d4ff',
            bodyColor: '#e0e0e0',
            borderColor: 'rgba(0, 212, 255, 0.3)',
            borderWidth: 1,
            padding: 12,
            displayColors: true
        }
    },
    scales: {
        y: {
            ticks: {
                color: '#999',
                font: { size: 11 }
            },
            grid: {
                color: 'rgba(255, 255, 255, 0.05)',
                drawBorder: false
            },
            title: {
                color: '#999',
                font: { size: 12 }
            }
        },
        x: {
            ticks: {
                color: '#999',
                font: { size: 11 }
            },
            grid: {
                color: 'rgba(255, 255, 255, 0.05)',
                drawBorder: false
            },
            title: {
                color: '#999',
                font: { size: 12 }
            }
        }
    }
};

// MAE vs Round Line Chart
const maeCtx = document.getElementById('maeChart').getContext('2d');
const maeChart = new Chart(maeCtx, {
    type: 'line',
    data: {
        labels: [],
        datasets: [{
            label: 'MAE (Mean Absolute Error)',
            data: [],
            borderColor: '#00d4ff',
            backgroundColor: 'rgba(0, 212, 255, 0.1)',
            tension: 0.4,
            fill: true,
            borderWidth: 2,
            pointRadius: 4,
            pointHoverRadius: 6,
            pointBackgroundColor: '#00d4ff',
            pointBorderColor: '#fff',
            pointBorderWidth: 2
        }, {
            label: 'Loss',
            data: [],
            borderColor: '#4ade80',
            backgroundColor: 'rgba(74, 222, 128, 0.1)',
            tension: 0.4,
            fill: true,
            borderWidth: 2,
            pointRadius: 4,
            pointHoverRadius: 6,
            pointBackgroundColor: '#4ade80',
            pointBorderColor: '#fff',
            pointBorderWidth: 2
        }]
    },
    options: {
        ...darkThemeConfig,
        plugins: {
            ...darkThemeConfig.plugins,
            title: {
                ...darkThemeConfig.plugins.title,
                display: true,
                text: 'Model Performance Over Rounds'
            },
            tooltip: {
                ...darkThemeConfig.plugins.tooltip,
                callbacks: {
                    label: function(context) {
                        let label = context.dataset.label || '';
                        if (label) {
                            label += ': ';
                        }
                        label += context.parsed.y.toFixed(4);
                        return label;
                    }
                }
            }
        },
        scales: {
            ...darkThemeConfig.scales,
            y: {
                ...darkThemeConfig.scales.y,
                beginAtZero: false,
                title: {
                    display: true,
                    text: 'Metric Value',
                    color: '#999'
                }
            },
            x: {
                ...darkThemeConfig.scales.x,
                title: {
                    display: true,
                    text: 'Training Round',
                    color: '#999'
                }
            }
        }
    }
});

// Tenant Participation Bar Chart
const tenantCtx = document.getElementById('tenantChart').getContext('2d');
const tenantChart = new Chart(tenantCtx, {
    type: 'bar',
    data: {
        labels: [],
        datasets: [{
            label: 'Rounds Contributed',
            data: [],
            backgroundColor: 'rgba(0, 212, 255, 0.7)',
            borderColor: '#00d4ff',
            borderWidth: 1,
            borderRadius: 4,
            barThickness: 'flex',
            maxBarThickness: 40
        }]
    },
    options: {
        ...darkThemeConfig,
        plugins: {
            ...darkThemeConfig.plugins,
            title: {
                ...darkThemeConfig.plugins.title,
                display: true,
                text: 'Tenant Participation Count'
            },
            tooltip: {
                ...darkThemeConfig.plugins.tooltip,
                callbacks: {
                    label: function(context) {
                        return `Rounds: ${context.parsed.y}`;
                    },
                    afterLabel: function(context) {
                        const tenantId = context.label;
                        const stats = window.tenantStatsCache?.[tenantId];
                        if (stats) {
                            return [
                                `Improvement Rate: ${(stats.improvement_rate * 100).toFixed(1)}%`,
                                `Avg Loss Δ: ${stats.avg_loss_improvement_pct.toFixed(2)}%`
                            ];
                        }
                        return [];
                    }
                }
            }
        },
        scales: {
            ...darkThemeConfig.scales,
            y: {
                ...darkThemeConfig.scales.y,
                beginAtZero: true,
                ticks: {
                    ...darkThemeConfig.scales.y.ticks,
                    stepSize: 1
                },
                title: {
                    display: true,
                    text: 'Number of Rounds',
                    color: '#999'
                }
            },
            x: {
                ...darkThemeConfig.scales.x,
                title: {
                    display: true,
                    text: 'Tenant ID',
                    color: '#999'
                }
            }
        }
    }
});

// ============================================================================
// DATA FETCHING AND UPDATES
// ============================================================================

// Cache for tenant stats
window.tenantStatsCache = {};

/**
 * Fetch performance data and update MAE chart
 */
async function updatePerformanceChart() {
    try {
        const response = await fetch(`${API_BASE_URL}/performance`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        const result = await response.json();
        
        if (result.success && result.data.length > 0) {
            const performance = result.data;
            
            // Update labels and datasets
            maeChart.data.labels = performance.map(p => `Round ${p.round_number}`);
            maeChart.data.datasets[0].data = performance.map(p => p.mae);
            maeChart.data.datasets[1].data = performance.map(p => p.loss);
            
            maeChart.update('none'); // Update without animation for smoother refresh
            
            // Update status indicator
            updateStatusIndicator('mae-status', true);
            
            // Update statistics display
            if (performance.length > 0) {
                const latest = performance[performance.length - 1];
                const first = performance[0];
                
                document.getElementById('current-mae').textContent = latest.mae.toFixed(4);
                document.getElementById('current-loss').textContent = latest.loss.toFixed(4);
                
                if (latest.mae_improvement_pct !== undefined) {
                    const maeImprovement = latest.mae_improvement_pct;
                    const maeElement = document.getElementById('mae-improvement');
                    maeElement.textContent = `${maeImprovement > 0 ? '↑' : '↓'} ${Math.abs(maeImprovement).toFixed(2)}%`;
                    maeElement.className = maeImprovement > 0 ? 'improvement-positive' : 'improvement-negative';
                }
            }
            
            console.log(`✓ Updated performance chart with ${performance.length} rounds`);
        } else {
            console.warn('No performance data available');
            updateStatusIndicator('mae-status', false);
        }
    } catch (error) {
        console.error('Failed to update performance chart:', error);
        updateStatusIndicator('mae-status', false);
    }
}

/**
 * Fetch tenant stats and update bar chart
 */
async function updateTenantChart() {
    try {
        const response = await fetch(`${API_BASE_URL}/tenant-stats`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        const result = await response.json();
        
        if (result.success && result.data && result.data.length > 0) {
            const tenants = result.data;
            
            // Sort by participation count (descending)
            tenants.sort((a, b) => b.rounds_contributed - a.rounds_contributed);
            
            // Take top 10 tenants for better visualization
            const topTenants = tenants.slice(0, 10);
            
            // Update cache for tooltip
            window.tenantStatsCache = {};
            topTenants.forEach(t => {
                window.tenantStatsCache[t.tenant_id.substring(0, 8) + '...'] = t;
            });
            
            // Update chart
            tenantChart.data.labels = topTenants.map(t => t.tenant_id.substring(0, 8) + '...');
            tenantChart.data.datasets[0].data = topTenants.map(t => t.rounds_contributed);
            
            // Color bars based on improvement rate
            tenantChart.data.datasets[0].backgroundColor = topTenants.map(t => {
                const rate = t.improvement_rate || 0;
                if (rate >= 0.8) return 'rgba(74, 222, 128, 0.7)'; // Green for high contribution
                if (rate >= 0.5) return 'rgba(0, 212, 255, 0.7)'; // Blue for medium
                return 'rgba(234, 179, 8, 0.7)'; // Yellow for lower
            });
            
            tenantChart.update('none');
            
            // Update status indicator
            updateStatusIndicator('tenant-status', true);
            
            // Update total tenants count
            document.getElementById('total-tenants').textContent = tenants.length;
            
            console.log(`✓ Updated tenant chart with ${topTenants.length} tenants (${tenants.length} total)`);
        } else {
            console.warn('No tenant data available');
            updateStatusIndicator('tenant-status', false);
        }
    } catch (error) {
        console.error('Failed to update tenant chart:', error);
        updateStatusIndicator('tenant-status', false);
    }
}

/**
 * Fetch improvement summary
 */
async function updateImprovementSummary() {
    try {
        const response = await fetch(`${API_BASE_URL}/improvement-summary`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        const result = await response.json();
        
        if (result.success) {
            const summary = result.data;
            
            // Update summary cards
            if (summary.total_rounds !== undefined) {
                document.getElementById('total-rounds').textContent = summary.total_rounds;
            }
            
            if (summary.total_mae_improvement_pct !== undefined) {
                const totalImprovement = summary.total_mae_improvement_pct;
                document.getElementById('total-improvement').textContent = `${totalImprovement.toFixed(2)}%`;
            }
            
            if (summary.mae_improvement_rate !== undefined) {
                const rate = summary.mae_improvement_rate * 100;
                document.getElementById('success-rate').textContent = `${rate.toFixed(1)}%`;
            }
            
            console.log('✓ Updated improvement summary');
        }
    } catch (error) {
        console.error('Failed to update improvement summary:', error);
    }
}

/**
 * Update status indicator
 */
function updateStatusIndicator(elementId, success) {
    const element = document.getElementById(elementId);
    if (element) {
        element.className = success ? 'status-indicator status-ok' : 'status-indicator status-error';
    }
}

/**
 * Initialize and start auto-refresh
 */
function initializeCharts() {
    console.log('Initializing Federated Learning Analytics Charts...');
    
    // Initial load
    updatePerformanceChart();
    updateTenantChart();
    updateImprovementSummary();
    
    // Auto-refresh
    setInterval(() => {
        updatePerformanceChart();
        updateTenantChart();
        updateImprovementSummary();
    }, REFRESH_INTERVAL);
    
    console.log(`Auto-refresh enabled (${REFRESH_INTERVAL / 1000}s interval)`);
}

// Start when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeCharts);
} else {
    initializeCharts();
}