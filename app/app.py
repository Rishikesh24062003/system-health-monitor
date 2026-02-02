#!/usr/bin/env python3
"""
Flask Web Application - System Health Monitoring Dashboard
"""

from flask import Flask, render_template, jsonify, request
import sys
import os
from pathlib import Path
from datetime import datetime
import logging

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.db_manager import DatabaseManager

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-key-do-not-use-in-production')

# Initialize database manager
db_manager = DatabaseManager('config/config.yaml')


@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('dashboard.html')


@app.route('/api/metrics/latest')
def get_latest_metrics():
    """API endpoint: Get latest system metrics"""
    try:
        hostname = request.args.get('hostname', None)
        metrics = db_manager.get_latest_metrics(hostname, limit=1)
        
        if len(metrics) > 0:
            # Convert MongoDB ObjectId to string
            for metric in metrics:
                if '_id' in metric:
                    metric['_id'] = str(metric['_id'])
                if 'collected_at' in metric:
                    if hasattr(metric['collected_at'], 'isoformat'):
                        metric['collected_at'] = metric['collected_at'].isoformat()
            
            return jsonify({
                'success': True,
                'data': metrics[0]
            })
        else:
            return jsonify({
                'success': False,
                'message': 'No metrics found'
            }), 404
            
    except Exception as e:
        logger.error(f"Error getting latest metrics: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/metrics/history')
def get_metrics_history():
    """API endpoint: Get historical metrics"""
    try:
        hostname = request.args.get('hostname', None)
        hours = int(request.args.get('hours', 24))
        
        metrics = db_manager.get_metrics_history(hostname, hours)
        
        # Convert MongoDB objects to JSON-serializable format
        result = []
        for metric in metrics:
            if '_id' in metric:
                del metric['_id']
            if 'collected_at' in metric:
                if hasattr(metric['collected_at'], 'isoformat'):
                    metric['collected_at'] = metric['collected_at'].isoformat()
            result.append(metric)
        
        return jsonify({
            'success': True,
            'data': result,
            'count': len(result)
        })
        
    except Exception as e:
        logger.error(f"Error getting metrics history: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/alerts/recent')
def get_recent_alerts():
    """API endpoint: Get recent alerts"""
    try:
        hours = int(request.args.get('hours', 24))
        limit = int(request.args.get('limit', 50))
        
        alerts = db_manager.get_recent_alerts(hours, limit)
        
        # Convert datetime objects to strings
        result = []
        for alert in alerts:
            alert_dict = dict(alert)
            if 'created_at' in alert_dict:
                alert_dict['created_at'] = alert_dict['created_at'].isoformat()
            if 'acknowledged_at' in alert_dict and alert_dict['acknowledged_at']:
                alert_dict['acknowledged_at'] = alert_dict['acknowledged_at'].isoformat()
            result.append(alert_dict)
        
        return jsonify({
            'success': True,
            'data': result,
            'count': len(result)
        })
        
    except Exception as e:
        logger.error(f"Error getting recent alerts: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/health/status')
def get_health_status():
    """API endpoint: Get overall system health status"""
    try:
        metrics = db_manager.get_latest_metrics(limit=1)
        
        if len(metrics) == 0:
            return jsonify({
                'success': True,
                'status': 'unknown',
                'message': 'No metrics available'
            })
        
        latest = metrics[0]
        
        # Determine health status based on metrics
        cpu = float(latest.get('cpu_usage', 0))
        memory = float(latest.get('memory', {}).get('usage_percent', 0))
        disk = float(latest.get('disk', {}).get('usage_percent', 0))
        
        status = 'healthy'
        issues = []
        
        if cpu > 95 or memory > 95 or disk > 95:
            status = 'critical'
            if cpu > 95:
                issues.append(f'CPU usage critical: {cpu:.1f}%')
            if memory > 95:
                issues.append(f'Memory usage critical: {memory:.1f}%')
            if disk > 95:
                issues.append(f'Disk usage critical: {disk:.1f}%')
        elif cpu > 80 or memory > 85 or disk > 90:
            status = 'warning'
            if cpu > 80:
                issues.append(f'CPU usage high: {cpu:.1f}%')
            if memory > 85:
                issues.append(f'Memory usage high: {memory:.1f}%')
            if disk > 90:
                issues.append(f'Disk usage high: {disk:.1f}%')
        
        # Handle timestamp serialization
        collected_at = latest.get('collected_at', datetime.now())
        if hasattr(collected_at, 'isoformat'):
            timestamp = collected_at.isoformat()
        else:
            timestamp = str(collected_at)
        
        return jsonify({
            'success': True,
            'status': status,
            'cpu_usage': cpu,
            'memory_usage': memory,
            'disk_usage': disk,
            'issues': issues,
            'timestamp': timestamp
        })
        
    except Exception as e:
        logger.error(f"Error getting health status: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/stats/summary')
def get_stats_summary():
    """API endpoint: Get statistics summary"""
    try:
        # Get metrics from last 24 hours
        metrics_24h = db_manager.get_metrics_history(hours=24)
        alerts_24h = db_manager.get_recent_alerts(hours=24)
        
        # Calculate averages
        if len(metrics_24h) > 0:
            avg_cpu = sum(m.get('cpu_usage', 0) for m in metrics_24h) / len(metrics_24h)
            avg_memory = sum(m.get('memory', {}).get('usage_percent', 0) for m in metrics_24h) / len(metrics_24h)
            avg_disk = sum(float(m.get('disk', {}).get('usage_percent', 0)) for m in metrics_24h) / len(metrics_24h)
        else:
            avg_cpu = avg_memory = avg_disk = 0
        
        # Count alerts by severity
        critical_count = sum(1 for a in alerts_24h if a.get('severity') == 'critical')
        warning_count = sum(1 for a in alerts_24h if a.get('severity') == 'warning')
        
        return jsonify({
            'success': True,
            'data': {
                'avg_cpu_24h': round(avg_cpu, 2),
                'avg_memory_24h': round(avg_memory, 2),
                'avg_disk_24h': round(avg_disk, 2),
                'total_alerts_24h': len(alerts_24h),
                'critical_alerts_24h': critical_count,
                'warning_alerts_24h': warning_count,
                'data_points_24h': len(metrics_24h)
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting stats summary: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({
        'success': False,
        'error': 'Endpoint not found'
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500


if __name__ == '__main__':
    print("=" * 60)
    print("System Health Monitoring Dashboard")
    print("=" * 60)
    print(f"Starting Flask application...")
    print(f"Dashboard URL: http://localhost:5001")
    print(f"API URL: http://localhost:5001/api")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5001, debug=True)

