// Fetch feature importance data and visualize with explanations
async function loadFeatureImportance() {
    try {
        const response = await fetch('/explainability');
        const data = await response.json();
        
        renderFeatureImportanceChart(data.features);
        displayExplanations(data.features);
    } catch (error) {
        console.error('Failed to load feature importance:', error);
    }
}

function renderFeatureImportanceChart(features) {
    // Sort by importance score descending
    const sorted = features.sort((a, b) => b.importance - a.importance);
    
    const ctx = document.getElementById('featureChart');
    if (!ctx) return;
    
    new Chart(ctx, {
        type: 'barh',
        data: {
            labels: sorted.map(f => f.name),
            datasets: [{
                label: 'Importance Score',
                data: sorted.map(f => f.importance),
                backgroundColor: 'rgba(54, 162, 235, 0.7)',
                borderColor: 'rgba(54, 162, 235, 1)',
                borderWidth: 1
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            plugins: {
                title: { display: true, text: 'Feature Importance Ranking' }
            },
            scales: {
                x: { beginAtZero: true, max: 1 }
            }
        }
    });
}

function displayExplanations(features) {
    const container = document.getElementById('explanations');
    if (!container) return;
    
    container.innerHTML = features
        .sort((a, b) => b.importance - a.importance)
        .map(f => `
            <div class="explanation-card">
                <h4>${f.name}</h4>
                <p><strong>Impact:</strong> ${(f.importance * 100).toFixed(1)}%</p>
                <p>${f.description || 'This feature significantly influences model predictions.'}</p>
            </div>
        `).join('');
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', loadFeatureImportance);