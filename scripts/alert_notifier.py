#!/usr/bin/env python3
"""
Alert Notifier - Sends email/Slack notifications for system alerts
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

logger = logging.getLogger(__name__)


class AlertNotifier:
    """Sends alert notifications via Email and Slack"""
    
    def __init__(self, config_path='config/config.yaml'):
        self.config = self._load_config(config_path)
        self.email_config = self.config.get('alerts', {}).get('email', {})
        self.slack_config = self.config.get('alerts', {}).get('slack', {})
        
    def _load_config(self, config_path):
        """Load configuration from YAML file"""
        config_file = Path(__file__).parent.parent / config_path
        
        if HAS_YAML and config_file.exists():
            try:
                with open(config_file, 'r') as f:
                    return yaml.safe_load(f)
            except Exception as e:
                logger.warning(f"Error loading config: {e}")
        
        # Default configuration
        return {
            'alerts': {
                'email': {
                    'enabled': False,
                    'smtp_server': 'smtp.gmail.com',
                    'smtp_port': 587,
                    'sender': '',
                    'password': '',
                    'recipients': []
                },
                'slack': {
                    'enabled': False,
                    'webhook_url': ''
                }
            }
        }
    
    def send_alert(self, alert_data):
        """
        Send alert through all configured channels
        
        Args:
            alert_data: dict with keys: hostname, metric, value, threshold, severity, message
        """
        results = {
            'email': None,
            'slack': None
        }
        
        # Send email if enabled
        if self.email_config.get('enabled', False):
            try:
                results['email'] = self._send_email_alert(alert_data)
                logger.info(f"Email alert sent for {alert_data['metric']}")
            except Exception as e:
                logger.error(f"Failed to send email alert: {e}")
                results['email'] = False
        
        # Send Slack notification if enabled
        if self.slack_config.get('enabled', False):
            try:
                results['slack'] = self._send_slack_alert(alert_data)
                logger.info(f"Slack alert sent for {alert_data['metric']}")
            except Exception as e:
                logger.error(f"Failed to send Slack alert: {e}")
                results['slack'] = False
        
        return results
    
    def _send_email_alert(self, alert_data):
        """Send alert via email"""
        sender = self.email_config.get('sender')
        password = self.email_config.get('password')
        recipients = self.email_config.get('recipients', [])
        smtp_server = self.email_config.get('smtp_server', 'smtp.gmail.com')
        smtp_port = self.email_config.get('smtp_port', 587)
        
        if not sender or not password or not recipients:
            logger.warning("Email not configured properly")
            return False
        
        # Create email
        severity = alert_data.get('severity', 'warning').upper()
        subject = f"🚨 [{severity}] System Alert: {alert_data['metric']} on {alert_data['hostname']}"
        
        # HTML email body
        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
                .container {{ background: white; border-radius: 8px; padding: 20px; max-width: 600px; margin: 0 auto; }}
                .header {{ background: {'#ef4444' if severity == 'CRITICAL' else '#f59e0b'}; color: white; padding: 15px; border-radius: 8px 8px 0 0; margin: -20px -20px 20px -20px; }}
                .metric {{ font-size: 24px; font-weight: bold; color: #1e293b; }}
                .value {{ font-size: 48px; font-weight: bold; color: {'#ef4444' if severity == 'CRITICAL' else '#f59e0b'}; }}
                .details {{ background: #f8fafc; padding: 15px; border-radius: 8px; margin-top: 20px; }}
                .footer {{ color: #64748b; font-size: 12px; margin-top: 20px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h2>⚠️ System Health Alert</h2>
                </div>
                <div class="metric">{alert_data['metric'].replace('_', ' ').title()}</div>
                <div class="value">{alert_data['value']:.1f}%</div>
                <p>{alert_data.get('message', 'Threshold exceeded')}</p>
                <div class="details">
                    <p><strong>Host:</strong> {alert_data['hostname']}</p>
                    <p><strong>Threshold:</strong> {alert_data['threshold']}%</p>
                    <p><strong>Severity:</strong> {severity}</p>
                    <p><strong>Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                </div>
                <div class="footer">
                    <p>This alert was sent by System Health Monitor</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = sender
        msg['To'] = ', '.join(recipients)
        
        # Plain text version
        text_body = f"""
System Health Alert - {severity}

Metric: {alert_data['metric']}
Value: {alert_data['value']:.1f}%
Threshold: {alert_data['threshold']}%
Host: {alert_data['hostname']}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

{alert_data.get('message', '')}
        """
        
        msg.attach(MIMEText(text_body, 'plain'))
        msg.attach(MIMEText(html_body, 'html'))
        
        # Send email
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(sender, password)
            server.sendmail(sender, recipients, msg.as_string())
        
        return True
    
    def _send_slack_alert(self, alert_data):
        """Send alert via Slack webhook"""
        if not HAS_REQUESTS:
            logger.warning("requests library not installed, Slack alerts disabled")
            return False
        
        webhook_url = self.slack_config.get('webhook_url')
        if not webhook_url:
            logger.warning("Slack webhook URL not configured")
            return False
        
        severity = alert_data.get('severity', 'warning')
        color = '#ef4444' if severity == 'critical' else '#f59e0b'
        emoji = '🔴' if severity == 'critical' else '⚠️'
        
        # Create Slack message with blocks
        payload = {
            "attachments": [
                {
                    "color": color,
                    "blocks": [
                        {
                            "type": "header",
                            "text": {
                                "type": "plain_text",
                                "text": f"{emoji} System Health Alert",
                                "emoji": True
                            }
                        },
                        {
                            "type": "section",
                            "fields": [
                                {
                                    "type": "mrkdwn",
                                    "text": f"*Metric:*\n{alert_data['metric'].replace('_', ' ').title()}"
                                },
                                {
                                    "type": "mrkdwn",
                                    "text": f"*Value:*\n{alert_data['value']:.1f}%"
                                },
                                {
                                    "type": "mrkdwn",
                                    "text": f"*Threshold:*\n{alert_data['threshold']}%"
                                },
                                {
                                    "type": "mrkdwn",
                                    "text": f"*Severity:*\n{severity.upper()}"
                                }
                            ]
                        },
                        {
                            "type": "context",
                            "elements": [
                                {
                                    "type": "mrkdwn",
                                    "text": f"🖥️ *Host:* {alert_data['hostname']} | 🕐 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                                }
                            ]
                        }
                    ]
                }
            ]
        }
        
        response = requests.post(
            webhook_url,
            json=payload,
            headers={'Content-Type': 'application/json'},
            timeout=10
        )
        
        return response.status_code == 200
    
    def send_test_alert(self):
        """Send a test alert to verify configuration"""
        test_alert = {
            'hostname': 'test-server',
            'metric': 'cpu_usage',
            'value': 95.5,
            'threshold': 80.0,
            'severity': 'warning',
            'message': 'This is a test alert to verify notification configuration'
        }
        
        return self.send_alert(test_alert)


# CLI interface for testing
if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Test alert notifications')
    parser.add_argument('--test', action='store_true', help='Send a test alert')
    args = parser.parse_args()
    
    logging.basicConfig(level=logging.INFO)
    notifier = AlertNotifier()
    
    if args.test:
        print("Sending test alert...")
        results = notifier.send_test_alert()
        print(f"Results: {results}")
    else:
        print("Alert Notifier Configuration:")
        print(f"  Email enabled: {notifier.email_config.get('enabled', False)}")
        print(f"  Slack enabled: {notifier.slack_config.get('enabled', False)}")
        print("\nRun with --test to send a test alert")
