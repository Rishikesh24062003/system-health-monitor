#!/usr/bin/env python3
"""
Anomaly Detector - Checks metrics against thresholds and generates alerts
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Try to import AlertNotifier for notifications
try:
    from scripts.alert_notifier import AlertNotifier
    HAS_NOTIFIER = True
except ImportError:
    HAS_NOTIFIER = False


class AnomalyDetector:
    """Detects anomalies in metrics and generates alerts"""
    
    def __init__(self, db_manager, config_path='config/config.yaml'):
        self.db_manager = db_manager
        self.alert_rules = self.load_alert_rules()
        
        # Initialize notifier for email/Slack alerts
        if HAS_NOTIFIER:
            try:
                self.notifier = AlertNotifier(config_path)
                logger.info("Alert notifier initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize notifier: {e}")
                self.notifier = None
        else:
            self.notifier = None
    
    def load_alert_rules(self):
        """Load alert rules from database or use defaults"""
        rules = self.db_manager.get_alert_rules()
        
        if rules:
            return rules
        else:
            # Default rules if database is not available
            logger.info("Using default alert rules")
            return [
                {
                    'metric_name': 'cpu_usage',
                    'threshold': 80.0,
                    'comparison': 'greater',
                    'severity': 'warning',
                    'enabled': True
                },
                {
                    'metric_name': 'memory_usage',
                    'threshold': 85.0,
                    'comparison': 'greater',
                    'severity': 'warning',
                    'enabled': True
                },
                {
                    'metric_name': 'disk_usage',
                    'threshold': 90.0,
                    'comparison': 'greater',
                    'severity': 'critical',
                    'enabled': True
                },
                {
                    'metric_name': 'cpu_usage',
                    'threshold': 95.0,
                    'comparison': 'greater',
                    'severity': 'critical',
                    'enabled': True
                }
            ]
    
    def check_thresholds(self, metrics):
        """Check metrics against alert rules and generate alerts"""
        alerts = []
        hostname = metrics.get('hostname', 'unknown')
        
        for rule in self.alert_rules:
            if not rule.get('enabled', True):
                continue
            
            metric_name = rule['metric_name']
            threshold = float(rule['threshold'])
            comparison = rule.get('comparison', 'greater')
            severity = rule.get('severity', 'warning')
            
            # Extract metric value based on metric name
            metric_value = self.extract_metric_value(metrics, metric_name)
            
            if metric_value is None:
                continue
            
            # Check threshold
            triggered = False
            if comparison == 'greater' and metric_value > threshold:
                triggered = True
            elif comparison == 'less' and metric_value < threshold:
                triggered = True
            elif comparison == 'equal' and abs(metric_value - threshold) < 0.01:
                triggered = True
            
            if triggered:
                alert = {
                    'hostname': hostname,
                    'metric': metric_name,
                    'value': metric_value,
                    'threshold': threshold,
                    'severity': severity,
                    'message': f"{metric_name} is {metric_value:.2f}% (threshold: {threshold}%)",
                    'timestamp': datetime.now()
                }
                
                alerts.append(alert)
                
                # Store alert in database
                self.db_manager.store_alert(alert)
                
                # Send notifications (email/Slack)
                if self.notifier:
                    try:
                        self.notifier.send_alert(alert)
                    except Exception as e:
                        logger.error(f"Failed to send notification: {e}")
                
                logger.warning(f"Alert triggered: {alert['message']}")
        
        return alerts
    
    def extract_metric_value(self, metrics, metric_name):
        """Extract metric value from metrics dictionary"""
        try:
            if metric_name == 'cpu_usage':
                return float(metrics.get('cpu_usage', 0))
            
            elif metric_name == 'memory_usage':
                return float(metrics.get('memory', {}).get('usage_percent', 0))
            
            elif metric_name == 'disk_usage':
                return float(metrics.get('disk', {}).get('usage_percent', 0))
            
            elif metric_name == 'swap_usage':
                return float(metrics.get('swap', {}).get('usage_percent', 0))
            
            elif metric_name == 'load_average':
                return float(metrics.get('load_average', 0))
            
            else:
                logger.warning(f"Unknown metric name: {metric_name}")
                return None
                
        except (ValueError, TypeError, KeyError) as e:
            logger.error(f"Error extracting metric {metric_name}: {e}")
            return None
    
    def get_health_status(self, metrics):
        """Determine overall health status based on metrics"""
        cpu = float(metrics.get('cpu_usage', 0))
        memory = float(metrics.get('memory', {}).get('usage_percent', 0))
        disk = float(metrics.get('disk', {}).get('usage_percent', 0))
        
        # Critical if any metric exceeds critical threshold
        if cpu > 95 or memory > 95 or disk > 95:
            return 'critical'
        
        # Warning if any metric exceeds warning threshold
        if cpu > 80 or memory > 85 or disk > 90:
            return 'warning'
        
        # Healthy otherwise
        return 'healthy'
