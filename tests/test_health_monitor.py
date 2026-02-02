#!/usr/bin/env python3
"""
Unit Tests for System Health Monitor
Run with: pytest tests/ -v
"""

import pytest
import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestShellScripts:
    """Tests for shell scripts - verify they produce valid JSON"""
    
    @pytest.fixture
    def scripts_dir(self):
        return Path(__file__).parent.parent / 'scripts'
    
    def test_collect_metrics_produces_valid_json(self, scripts_dir):
        """Test that collect_metrics.sh outputs valid JSON"""
        result = subprocess.run(
            ['bash', str(scripts_dir / 'collect_metrics.sh')],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        assert result.returncode == 0, f"Script failed: {result.stderr}"
        
        # Parse JSON
        data = json.loads(result.stdout)
        
        # Verify required fields
        assert 'timestamp' in data
        assert 'hostname' in data
        assert 'cpu_usage' in data
        assert 'memory' in data
        assert 'disk' in data
        
        # Verify types
        assert isinstance(data['cpu_usage'], (int, float))
        assert isinstance(data['memory'], dict)
        assert 'usage_percent' in data['memory']
    
    def test_process_monitor_produces_valid_json(self, scripts_dir):
        """Test that process_monitor.sh outputs valid JSON"""
        result = subprocess.run(
            ['bash', str(scripts_dir / 'process_monitor.sh')],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        assert result.returncode == 0, f"Script failed: {result.stderr}"
        
        data = json.loads(result.stdout)
        
        assert 'top_cpu_processes' in data
        assert 'top_mem_processes' in data
        assert isinstance(data['top_cpu_processes'], list)
        assert isinstance(data['top_mem_processes'], list)
    
    def test_service_health_produces_valid_json(self, scripts_dir):
        """Test that service_health.sh outputs valid JSON"""
        result = subprocess.run(
            ['bash', str(scripts_dir / 'service_health.sh')],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        assert result.returncode == 0, f"Script failed: {result.stderr}"
        
        data = json.loads(result.stdout)
        
        assert 'services' in data
        assert isinstance(data['services'], list)


class TestDatabaseManager:
    """Tests for DatabaseManager class"""
    
    @pytest.fixture
    def db_manager(self):
        """Create a DatabaseManager in demo mode"""
        from scripts.db_manager import DatabaseManager
        
        # Mock config to ensure demo mode
        with patch.object(DatabaseManager, 'connect_databases') as mock_connect:
            manager = DatabaseManager.__new__(DatabaseManager)
            manager.config = {'database': {'postgres': {}, 'mongodb': {}}}
            manager.pg_conn = None
            manager.mongo_client = None
            manager.mongo_db = None
            manager.demo_mode = True
            manager._demo_metrics = []
            manager._demo_alerts = []
        
        return manager
    
    def test_demo_mode_stores_metrics(self, db_manager):
        """Test that metrics are stored in demo mode"""
        from collections import deque
        db_manager._demo_metrics = deque(maxlen=500)
        
        test_metric = {
            'hostname': 'test-host',
            'cpu_usage': 50.0,
            'memory': {'usage_percent': 60.0}
        }
        
        db_manager.store_system_metrics(test_metric)
        
        assert len(db_manager._demo_metrics) == 1
        assert db_manager._demo_metrics[0]['hostname'] == 'test-host'
        assert 'collected_at' in db_manager._demo_metrics[0]
    
    def test_get_latest_metrics_demo_mode(self, db_manager):
        """Test retrieving latest metrics in demo mode"""
        from collections import deque
        db_manager._demo_metrics = deque(maxlen=500)
        
        # Add some test data
        for i in range(5):
            db_manager._demo_metrics.append({
                'hostname': 'test-host',
                'cpu_usage': 50 + i,
                'collected_at': datetime.now()
            })
        
        result = db_manager.get_latest_metrics(limit=1)
        
        assert len(result) == 1
        assert result[0]['cpu_usage'] == 54  # Last one added
    
    def test_get_metrics_history_demo_mode(self, db_manager):
        """Test retrieving metrics history in demo mode"""
        from collections import deque
        db_manager._demo_metrics = deque(maxlen=500)
        
        now = datetime.now()
        
        # Add metrics from different times
        db_manager._demo_metrics.append({
            'hostname': 'test-host',
            'cpu_usage': 50,
            'collected_at': now - timedelta(hours=2)
        })
        db_manager._demo_metrics.append({
            'hostname': 'test-host',
            'cpu_usage': 60,
            'collected_at': now - timedelta(hours=25)  # Outside 24h window
        })
        
        result = db_manager.get_metrics_history(hours=24)
        
        assert len(result) == 1
        assert result[0]['cpu_usage'] == 50


class TestAnomalyDetector:
    """Tests for AnomalyDetector class"""
    
    @pytest.fixture
    def detector(self):
        """Create an AnomalyDetector with mock db_manager"""
        from scripts.anomaly_detector import AnomalyDetector
        
        mock_db = Mock()
        mock_db.get_alert_rules.return_value = []
        mock_db.store_alert = Mock()
        
        detector = AnomalyDetector(mock_db)
        return detector
    
    def test_extract_cpu_usage(self, detector):
        """Test extracting CPU usage from metrics"""
        metrics = {'cpu_usage': 75.5}
        
        result = detector.extract_metric_value(metrics, 'cpu_usage')
        
        assert result == 75.5
    
    def test_extract_memory_usage(self, detector):
        """Test extracting memory usage from metrics"""
        metrics = {'memory': {'usage_percent': 82.3}}
        
        result = detector.extract_metric_value(metrics, 'memory_usage')
        
        assert result == 82.3
    
    def test_extract_disk_usage(self, detector):
        """Test extracting disk usage from metrics"""
        metrics = {'disk': {'usage_percent': 45.0}}
        
        result = detector.extract_metric_value(metrics, 'disk_usage')
        
        assert result == 45.0
    
    def test_get_health_status_healthy(self, detector):
        """Test health status is healthy when all metrics are low"""
        metrics = {
            'cpu_usage': 30,
            'memory': {'usage_percent': 50},
            'disk': {'usage_percent': 40}
        }
        
        result = detector.get_health_status(metrics)
        
        assert result == 'healthy'
    
    def test_get_health_status_warning(self, detector):
        """Test health status is warning when memory is high"""
        metrics = {
            'cpu_usage': 30,
            'memory': {'usage_percent': 90},  # Above 85%
            'disk': {'usage_percent': 40}
        }
        
        result = detector.get_health_status(metrics)
        
        assert result == 'warning'
    
    def test_get_health_status_critical(self, detector):
        """Test health status is critical when CPU is very high"""
        metrics = {
            'cpu_usage': 98,  # Above 95%
            'memory': {'usage_percent': 50},
            'disk': {'usage_percent': 40}
        }
        
        result = detector.get_health_status(metrics)
        
        assert result == 'critical'
    
    def test_check_thresholds_triggers_alert(self, detector):
        """Test that threshold checking triggers alerts"""
        metrics = {
            'hostname': 'test-host',
            'cpu_usage': 85  # Should trigger default warning threshold of 80
        }
        
        alerts = detector.check_thresholds(metrics)
        
        assert len(alerts) > 0
        assert alerts[0]['metric'] == 'cpu_usage'


class TestAlertNotifier:
    """Tests for AlertNotifier class"""
    
    @pytest.fixture
    def notifier(self):
        """Create an AlertNotifier with mock config"""
        from scripts.alert_notifier import AlertNotifier
        
        with patch.object(AlertNotifier, '_load_config') as mock_config:
            mock_config.return_value = {
                'alerts': {
                    'email': {'enabled': False},
                    'slack': {'enabled': False}
                }
            }
            notifier = AlertNotifier()
        
        return notifier
    
    def test_send_alert_returns_results(self, notifier):
        """Test that send_alert returns results dict"""
        alert_data = {
            'hostname': 'test-host',
            'metric': 'cpu_usage',
            'value': 90.0,
            'threshold': 80.0,
            'severity': 'warning'
        }
        
        results = notifier.send_alert(alert_data)
        
        assert 'email' in results
        assert 'slack' in results
    
    @patch('smtplib.SMTP')
    def test_email_alert_format(self, mock_smtp, notifier):
        """Test email alert formatting"""
        notifier.email_config = {
            'enabled': True,
            'smtp_server': 'smtp.test.com',
            'smtp_port': 587,
            'sender': 'test@test.com',
            'password': 'testpass',
            'recipients': ['admin@test.com']
        }
        
        alert_data = {
            'hostname': 'test-host',
            'metric': 'cpu_usage',
            'value': 90.0,
            'threshold': 80.0,
            'severity': 'critical',
            'message': 'CPU is high'
        }
        
        # This should attempt to send email (mocked)
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_server
        
        result = notifier._send_email_alert(alert_data)
        
        assert result == True
        mock_server.starttls.assert_called_once()
        mock_server.login.assert_called_once()


class TestFlaskApp:
    """Tests for Flask API endpoints"""
    
    @pytest.fixture
    def client(self):
        """Create Flask test client"""
        # Need to mock database before importing app
        with patch('scripts.db_manager.DatabaseManager') as MockDB:
            mock_db = Mock()
            mock_db.get_latest_metrics.return_value = [{
                'hostname': 'test-host',
                'cpu_usage': 50.0,
                'memory': {'usage_percent': 60.0, 'total': 8192, 'used': 4096},
                'disk': {'usage_percent': 45.0},
                'collected_at': datetime.now()
            }]
            mock_db.get_metrics_history.return_value = []
            mock_db.get_recent_alerts.return_value = []
            MockDB.return_value = mock_db
            
            from app.app import app
            app.config['TESTING'] = True
            
            with app.test_client() as client:
                yield client
    
    def test_index_returns_200(self, client):
        """Test that index page returns 200"""
        response = client.get('/')
        assert response.status_code == 200
    
    def test_health_status_endpoint(self, client):
        """Test health status API endpoint"""
        response = client.get('/api/health/status')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert 'success' in data
        assert 'status' in data
    
    def test_metrics_latest_endpoint(self, client):
        """Test latest metrics API endpoint"""
        response = client.get('/api/metrics/latest')
        
        # Could be 200 or 404 depending on data
        assert response.status_code in [200, 404]
    
    def test_alerts_recent_endpoint(self, client):
        """Test recent alerts API endpoint"""
        response = client.get('/api/alerts/recent')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert 'success' in data


# Run tests if executed directly
if __name__ == '__main__':
    pytest.main([__file__, '-v'])
