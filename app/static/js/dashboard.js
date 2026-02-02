// Dashboard JavaScript - System Health Monitor

let metricsChart = null;
let currentTimeRange = 24; // hours
let refreshInterval = null;

// Initialize dashboard on page load
document.addEventListener('DOMContentLoaded', function() {
    console.log('Initializing System Health Monitor Dashboard...');
    initializeChart();
    fetchLatestMetrics();
    fetchMetricsHistory(currentTimeRange);
    fetchRecentAlerts();
    fetchStatsSummary();
    
    // Auto-refresh every 30 seconds
    refreshInterval = setInterval(() => {
        fetchLatestMetrics();
        fetchRecentAlerts();
        fetchStatsSummary();
    }, 30000);
    
    console.log('Dashboard initialized successfully');
});

// Initialize Chart.js
function initializeChart() {
    const ctx = document.getElementById('metricsChart');
    if (!ctx) return;
    
    metricsChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: 'CPU Usage (%)',
                    data: [],
                    borderColor: 'rgb(96, 165, 250)',
                    backgroundColor: 'rgba(96, 165, 250, 0.1)',
                    tension: 0.4,
                    fill: true
                },
                {
                    label: 'Memory Usage (%)',
                    data: [],
                    borderColor: 'rgb(167, 139, 250)',
                    backgroundColor: 'rgba(167, 139, 250, 0.1)',
                    tension: 0.4,
                    fill: true
                },
                {
                    label: 'Disk Usage (%)',
                    data: [],
                    borderColor: 'rgb(245, 158, 11)',
                    backgroundColor: 'rgba(245, 158, 11, 0.1)',
                    tension: 0.4,
                    fill: true
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                intersect: false,
                mode: 'index'
            },
            plugins: {
                legend: {
                    labels: {
                        color: '#f1f5f9',
                        padding: 15,
                        font: {
                            size: 13
                        }
                    }
                },
                tooltip: {
                    backgroundColor: 'rgba(15, 23, 42, 0.95)',
                    padding: 12,
                    titleColor: '#f1f5f9',
                    bodyColor: '#f1f5f9',
                    borderColor: '#334155',
                    borderWidth: 1
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    ticks: {
                        color: '#94a3b8',
                        callback: function(value) {
                            return value + '%';
                        }
                    },
                    grid: {
                        color: 'rgba(51, 65, 85, 0.3)'
                    }
                },
                x: {
                    ticks: {
                        color: '#94a3b8',
                        maxTicksLimit: 12
                    },
                    grid: {
                        color: 'rgba(51, 65, 85, 0.3)'
                    }
                }
            }
        }
    });
}

// Fetch latest metrics
async function fetchLatestMetrics() {
    try {
        const response = await fetch('/api/metrics/latest');
        const result = await response.json();
        
        if (result.success && result.data) {
            updateHealthCards(result.data);
            updateSystemInfo(result.data);
            updateConnectionStatus(true);
            updateLastUpdateTime();
        } else {
            console.error('No metrics data available');
            updateConnectionStatus(false);
        }
    } catch (error) {
        console.error('Error fetching latest metrics:', error);
        updateConnectionStatus(false);
    }
}

// Fetch metrics history
async function fetchMetricsHistory(hours) {
    try {
        const response = await fetch(`/api/metrics/history?hours=${hours}`);
        const result = await response.json();
        
        if (result.success && result.data) {
            updateChart(result.data);
        }
    } catch (error) {
        console.error('Error fetching metrics history:', error);
    }
}

// Fetch recent alerts
async function fetchRecentAlerts() {
    try {
        const response = await fetch('/api/alerts/recent?hours=24&limit=10');
        const result = await response.json();
        
        if (result.success) {
            updateAlertsList(result.data);
        }
    } catch (error) {
        console.error('Error fetching alerts:', error);
    }
}

// Fetch statistics summary
async function fetchStatsSummary() {
    try {
        const response = await fetch('/api/stats/summary');
        const result = await response.json();
        
        if (result.success) {
            updateStatistics(result.data);
        }
    } catch (error) {
        console.error('Error fetching statistics:', error);
    }
}

// Update health cards
function updateHealthCards(metrics) {
    const cpu = parseFloat(metrics.cpu_usage || 0);
    const memory = parseFloat(metrics.memory?.usage_percent || 0);
    const disk = parseFloat(metrics.disk?.usage_percent || 0);
    
    // CPU Card
    document.getElementById('cpu-value').textContent = cpu.toFixed(1) + '%';
    document.getElementById('cpu-bar').style.width = cpu + '%';
    updateCardColor('cpu-card', cpu, 80, 95);
    
    // Memory Card
    document.getElementById('memory-value').textContent = memory.toFixed(1) + '%';
    document.getElementById('memory-bar').style.width = memory + '%';
    updateCardColor('memory-card', memory, 85, 95);
    
    // Disk Card
    document.getElementById('disk-value').textContent = disk.toFixed(1) + '%';
    document.getElementById('disk-bar').style.width = disk + '%';
    updateCardColor('disk-card', disk, 90, 95);
    
    // Overall Status
    updateOverallStatus(cpu, memory, disk);
}

// Update card color based on threshold
function updateCardColor(cardId, value, warningThreshold, criticalThreshold) {
    const card = document.getElementById(cardId);
    card.classList.remove('status-healthy', 'status-warning', 'status-critical');
    
    if (value >= criticalThreshold) {
        card.style.borderLeft = '4px solid #ef4444';
    } else if (value >= warningThreshold) {
        card.style.borderLeft = '4px solid #f59e0b';
    } else {
        card.style.borderLeft = '4px solid #10b981';
    }
}

// Update overall status
function updateOverallStatus(cpu, memory, disk) {
    const statusBadge = document.getElementById('system-status');
    const statusInfo = document.getElementById('status-info');
    
    let status = 'healthy';
    let statusText = 'All Systems Operational';
    let issues = [];
    
    if (cpu > 95 || memory > 95 || disk > 95) {
        status = 'critical';
        statusText = 'Critical Issues Detected';
        if (cpu > 95) issues.push('CPU critical');
        if (memory > 95) issues.push('Memory critical');
        if (disk > 95) issues.push('Disk critical');
    } else if (cpu > 80 || memory > 85 || disk > 90) {
        status = 'warning';
        statusText = 'Warning - High Usage';
        if (cpu > 80) issues.push('CPU high');
        if (memory > 85) issues.push('Memory high');
        if (disk > 90) issues.push('Disk high');
    }
    
    statusBadge.textContent = statusText;
    statusBadge.className = `status-badge ${status}`;
    statusInfo.textContent = issues.length > 0 ? issues.join(', ') : 'No issues detected';
}

// Update system information
function updateSystemInfo(metrics) {
    document.getElementById('hostname').textContent = metrics.hostname || '--';
    document.getElementById('load-avg').textContent = (metrics.load_average || '--');
    document.getElementById('process-count').textContent = metrics.process_count || '--';
    
    const rxBytes = formatBytes(metrics.network?.rx_bytes || 0);
    const txBytes = formatBytes(metrics.network?.tx_bytes || 0);
    document.getElementById('network-rx').textContent = rxBytes;
    document.getElementById('network-tx').textContent = txBytes;
    
    const memUsed = metrics.memory?.used || 0;
    const memTotal = metrics.memory?.total || 0;
    document.getElementById('memory-info').textContent = `${memUsed} MB / ${memTotal} MB`;
}

// Update chart with historical data
function updateChart(data) {
    if (!metricsChart || data.length === 0) return;
    
    const labels = [];
    const cpuData = [];
    const memoryData = [];
    const diskData = [];
    
    data.forEach(metric => {
        const time = new Date(metric.collected_at || metric.timestamp);
        labels.push(formatTime(time));
        cpuData.push(parseFloat(metric.cpu_usage || 0));
        memoryData.push(parseFloat(metric.memory?.usage_percent || 0));
        diskData.push(parseFloat(metric.disk?.usage_percent || 0));
    });
    
    metricsChart.data.labels = labels;
    metricsChart.data.datasets[0].data = cpuData;
    metricsChart.data.datasets[1].data = memoryData;
    metricsChart.data.datasets[2].data = diskData;
    metricsChart.update();
}

// Update alerts list
function updateAlertsList(alerts) {
    const alertsList = document.getElementById('alerts-list');
    
    if (alerts.length === 0) {
        alertsList.innerHTML = `
            <div class="alert-item info">
                <span class="alert-icon">✓</span>
                <div class="alert-content">
                    <div class="alert-message">No alerts in the last 24 hours</div>
                    <div class="alert-time">System healthy</div>
                </div>
            </div>
        `;
        return;
    }
    
    alertsList.innerHTML = '';
    alerts.slice(0, 5).forEach(alert => {
        const alertItem = document.createElement('div');
        alertItem.className = `alert-item ${alert.severity || 'warning'}`;
        
        const icon = alert.severity === 'critical' ? '🔴' : 
                    alert.severity === 'warning' ? '⚠️' : 'ℹ️';
        
        const time = new Date(alert.created_at);
        const timeStr = formatRelativeTime(time);
        
        alertItem.innerHTML = `
            <span class="alert-icon">${icon}</span>
            <div class="alert-content">
                <div class="alert-message">${alert.message || alert.metric_name}</div>
                <div class="alert-time">${timeStr} - ${alert.hostname}</div>
            </div>
        `;
        
        alertsList.appendChild(alertItem);
    });
}

// Update statistics
function updateStatistics(stats) {
    document.getElementById('avg-cpu').textContent = (stats.avg_cpu_24h || 0).toFixed(1) + '%';
    document.getElementById('avg-memory').textContent = (stats.avg_memory_24h || 0).toFixed(1) + '%';
    document.getElementById('avg-disk').textContent = (stats.avg_disk_24h || 0).toFixed(1) + '%';
    document.getElementById('total-alerts').textContent = stats.total_alerts_24h || 0;
    document.getElementById('critical-alerts').textContent = stats.critical_alerts_24h || 0;
    document.getElementById('warning-alerts').textContent = stats.warning_alerts_24h || 0;
}

// Update connection status
function updateConnectionStatus(connected) {
    const statusIndicator = document.getElementById('connection-status');
    const statusDot = statusIndicator.querySelector('.status-dot');
    const statusText = statusIndicator.querySelector('span:last-child');
    
    if (connected) {
        statusIndicator.style.background = 'rgba(16, 185, 129, 0.1)';
        statusDot.style.background = '#10b981';
        statusText.textContent = 'Connected';
    } else {
        statusIndicator.style.background = 'rgba(239, 68, 68, 0.1)';
        statusDot.style.background = '#ef4444';
        statusText.textContent = 'Disconnected';
    }
}

// Update last update time
function updateLastUpdateTime() {
    const now = new Date();
    document.getElementById('last-update').textContent = 
        `Last update: ${formatTime(now)}`;
}

// Change time range for chart
function changeTimeRange(hours) {
    currentTimeRange = hours;
    fetchMetricsHistory(hours);
    
    // Update active button
    document.querySelectorAll('.chart-controls .btn').forEach(btn => {
        btn.classList.remove('active');
    });
    event.target.classList.add('active');
}

// Refresh alerts manually
function refreshAlerts() {
    fetchRecentAlerts();
}

// Format bytes to human-readable
function formatBytes(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
}

// Format time to HH:MM
function formatTime(date) {
    return date.toLocaleTimeString('en-US', { 
        hour: '2-digit', 
        minute: '2-digit',
        hour12: false 
    });
}

// Format relative time
function formatRelativeTime(date) {
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    
    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins} min ago`;
    
    const diffHours = Math.floor(diffMins / 60);
    if (diffHours < 24) return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`;
    
    const diffDays = Math.floor(diffHours / 24);
    return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`;
}

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
    }
});
