#!/usr/bin/env python3
"""
Database Manager - Handles PostgreSQL and MongoDB operations
Includes demo mode for operation without databases
"""

import logging
from datetime import datetime, timedelta
from pathlib import Path
from collections import deque
import random

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages connections and operations for both PostgreSQL and MongoDB"""
    
    def __init__(self, config_path='config/config.yaml'):
        self.config = self.load_config(config_path)
        self.pg_conn = None
        self.mongo_client = None
        self.mongo_db = None
        self.demo_mode = False
        
        # In-memory storage for demo mode
        self._demo_metrics = deque(maxlen=500)
        self._demo_alerts = deque(maxlen=100)
        
        self.connect_databases()
    
    def load_config(self, config_path):
        """Load configuration from YAML file"""
        try:
            import yaml
            config_file = Path(__file__).parent.parent / config_path
            
            if config_file.exists():
                with open(config_file, 'r') as f:
                    return yaml.safe_load(f)
        except ImportError:
            logger.warning("PyYAML not installed, using default config")
        except Exception as e:
            logger.warning(f"Error loading config: {e}")
        
        # Default configuration
        return {
            'database': {
                'postgres': {
                    'host': 'localhost',
                    'port': 5432,
                    'database': 'health_monitor',
                    'user': 'monitor_user',
                    'password': 'monitor_pass'
                },
                'mongodb': {
                    'host': 'localhost',
                    'port': 27017,
                    'database': 'metrics_db'
                }
            }
        }
    
    def connect_databases(self):
        """Establish connections to both databases"""
        pg_connected = False
        mongo_connected = False
        
        # PostgreSQL connection
        try:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            
            pg_config = self.config['database']['postgres']
            self.pg_conn = psycopg2.connect(
                host=pg_config['host'],
                port=pg_config['port'],
                database=pg_config['database'],
                user=pg_config['user'],
                password=pg_config['password'],
                connect_timeout=5
            )
            self.pg_conn.autocommit = True
            logger.info("PostgreSQL connection established")
            pg_connected = True
        except ImportError:
            logger.warning("psycopg2 not installed - PostgreSQL features disabled")
        except Exception as e:
            logger.warning(f"PostgreSQL not available: {e}")
            self.pg_conn = None
        
        # MongoDB connection
        try:
            from pymongo import MongoClient
            
            mongo_config = self.config['database']['mongodb']
            connection_string = f"mongodb://{mongo_config['host']}:{mongo_config['port']}/"
            self.mongo_client = MongoClient(connection_string, serverSelectionTimeoutMS=3000)
            self.mongo_db = self.mongo_client[mongo_config['database']]
            # Test connection
            self.mongo_client.server_info()
            logger.info("MongoDB connection established")
            mongo_connected = True
        except ImportError:
            logger.warning("pymongo not installed - MongoDB features disabled")
        except Exception as e:
            logger.warning(f"MongoDB not available: {e}")
            self.mongo_client = None
            self.mongo_db = None
        
        # Enable demo mode if neither database is available
        if not pg_connected and not mongo_connected:
            self.demo_mode = True
            logger.info("🎮 DEMO MODE ENABLED - Using in-memory storage")
            self._generate_demo_data()
    
    def _generate_demo_data(self):
        """Generate sample demo data for visualization"""
        import socket
        hostname = socket.gethostname()
        
        # Generate 24 hours of historical data (one point per minute = 1440 points, but we'll do every 5 min)
        now = datetime.now()
        for i in range(288):  # 24 hours * 12 (5-min intervals)
            time_offset = timedelta(minutes=i * 5)
            timestamp = now - timedelta(hours=24) + time_offset
            
            # Create realistic-looking metrics with some variation
            base_cpu = 25 + 15 * (1 if i % 50 < 25 else 0)  # Periodic load
            base_memory = 55 + 10 * (i % 30) / 30
            
            metric = {
                'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'hostname': hostname,
                'collected_at': timestamp,
                'cpu_usage': round(base_cpu + random.uniform(-5, 15), 1),
                'memory': {
                    'total': 16384,
                    'used': round(8192 + random.uniform(-1000, 2000)),
                    'usage_percent': round(base_memory + random.uniform(-3, 8), 2)
                },
                'swap': {
                    'total': 4096,
                    'used': round(random.uniform(100, 500)),
                    'usage_percent': round(random.uniform(2, 12), 2)
                },
                'disk': {
                    'total': '500',
                    'used': '235',
                    'usage_percent': round(47 + random.uniform(-2, 5), 1)
                },
                'network': {
                    'rx_bytes': round(random.uniform(1e9, 5e9)),
                    'tx_bytes': round(random.uniform(5e8, 2e9))
                },
                'load_average': round(1.2 + random.uniform(-0.5, 1.5), 2),
                'process_count': round(250 + random.uniform(-20, 50))
            }
            self._demo_metrics.append(metric)
        
        # Generate some sample alerts
        alert_times = [now - timedelta(hours=h) for h in [2, 5, 12, 18]]
        alert_types = [
            ('cpu_usage', 85.2, 80, 'warning'),
            ('memory_usage', 92.1, 85, 'critical'),
            ('disk_usage', 88.5, 85, 'warning'),
            ('cpu_usage', 96.3, 95, 'critical')
        ]
        
        for time, (metric, value, threshold, severity) in zip(alert_times, alert_types):
            self._demo_alerts.append({
                'id': len(self._demo_alerts) + 1,
                'hostname': hostname,
                'metric_name': metric,
                'metric_value': value,
                'threshold_value': threshold,
                'severity': severity,
                'message': f"{metric} is {value}% (threshold: {threshold}%)",
                'created_at': time,
                'acknowledged': False
            })
        
        logger.info(f"Generated {len(self._demo_metrics)} demo metrics and {len(self._demo_alerts)} demo alerts")
    
    def store_system_metrics(self, metrics):
        """Store system metrics in MongoDB (time-series data)"""
        if self.demo_mode:
            metrics['collected_at'] = datetime.now()
            self._demo_metrics.append(metrics)
            logger.debug("Stored metrics in demo mode")
            return
        
        if self.mongo_db is None:
            logger.warning("MongoDB not connected, skipping metrics storage")
            return

        
        try:
            collection = self.mongo_db['system_metrics']
            
            # Add metadata
            metrics['collected_at'] = datetime.now()
            metrics['_id'] = f"{metrics['hostname']}_{int(datetime.now().timestamp())}"
            
            collection.insert_one(metrics)
            logger.debug("Stored system metrics in MongoDB")
            
        except Exception as e:
            logger.error(f"Failed to store system metrics: {e}")
    
    def store_process_data(self, process_data):
        """Store process information in MongoDB"""
        if self.demo_mode:
            return  # Skip in demo mode
        
        if self.mongo_db is None:
            return
        
        try:
            collection = self.mongo_db['process_snapshots']
            process_data['collected_at'] = datetime.now()
            collection.insert_one(process_data)
            logger.debug("Stored process data in MongoDB")
        except Exception as e:
            logger.error(f"Failed to store process data: {e}")
    
    def store_service_data(self, service_data):
        """Store service health data in MongoDB"""
        if self.demo_mode:
            return  # Skip in demo mode
        
        if self.mongo_db is None:
            return
        
        try:
            collection = self.mongo_db['service_logs']
            service_data['collected_at'] = datetime.now()
            collection.insert_one(service_data)
            logger.debug("Stored service data in MongoDB")
        except Exception as e:
            logger.error(f"Failed to store service data: {e}")
    
    def store_alert(self, alert_data):
        """Store alert incident in PostgreSQL"""
        if self.demo_mode:
            alert_data['id'] = len(self._demo_alerts) + 1
            alert_data['created_at'] = datetime.now()
            self._demo_alerts.append(alert_data)
            return
        
        if self.pg_conn is None:
            logger.warning("PostgreSQL not connected, skipping alert storage")
            return
        
        try:
            from psycopg2.extras import RealDictCursor
            with self.pg_conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO incidents (hostname, metric_name, metric_value, 
                                         threshold_value, severity, message, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    alert_data['hostname'],
                    alert_data['metric'],
                    alert_data['value'],
                    alert_data['threshold'],
                    alert_data.get('severity', 'warning'),
                    alert_data.get('message', ''),
                    datetime.now()
                ))
            logger.info(f"Stored alert for {alert_data['metric']}")
        except Exception as e:
            logger.error(f"Failed to store alert: {e}")
    
    def get_latest_metrics(self, hostname=None, limit=1):
        """Get latest metrics from MongoDB or demo storage"""
        if self.demo_mode:
            if not self._demo_metrics:
                return []
            metrics = list(self._demo_metrics)
            if hostname:
                metrics = [m for m in metrics if m.get('hostname') == hostname]
            return metrics[-limit:] if metrics else []
        
        if self.mongo_db is None:
            return []
        
        try:
            collection = self.mongo_db['system_metrics']
            query = {'hostname': hostname} if hostname else {}
            
            metrics = list(collection.find(query).sort('collected_at', -1).limit(limit))
            return metrics
        except Exception as e:
            logger.error(f"Failed to get latest metrics: {e}")
            return []
    
    def get_metrics_history(self, hostname=None, hours=24):
        """Get historical metrics from MongoDB or demo storage"""
        if self.demo_mode:
            start_time = datetime.now() - timedelta(hours=hours)
            metrics = [
                m for m in self._demo_metrics 
                if m.get('collected_at', datetime.min) >= start_time
            ]
            if hostname:
                metrics = [m for m in metrics if m.get('hostname') == hostname]
            return metrics
        
        if self.mongo_db is None:
            return []
        
        try:
            collection = self.mongo_db['system_metrics']
            start_time = datetime.now() - timedelta(hours=hours)
            
            query = {'collected_at': {'$gte': start_time}}
            if hostname:
                query['hostname'] = hostname
            
            metrics = list(collection.find(query).sort('collected_at', 1))
            return metrics
        except Exception as e:
            logger.error(f"Failed to get metrics history: {e}")
            return []
    
    def get_alert_rules(self):
        """Get alert rules from PostgreSQL"""
        if self.demo_mode or self.pg_conn is None:
            return []
        
        try:
            from psycopg2.extras import RealDictCursor
            with self.pg_conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute("""
                    SELECT * FROM alert_rules WHERE enabled = true
                """)
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"Failed to get alert rules: {e}")
            return []
    
    def get_recent_alerts(self, hours=24, limit=50):
        """Get recent alerts from PostgreSQL or demo storage"""
        if self.demo_mode:
            start_time = datetime.now() - timedelta(hours=hours)
            alerts = [
                a for a in self._demo_alerts
                if a.get('created_at', datetime.min) >= start_time
            ]
            return sorted(alerts, key=lambda x: x.get('created_at', datetime.min), reverse=True)[:limit]
        
        if self.pg_conn is None:
            return []
        
        try:
            from psycopg2.extras import RealDictCursor
            with self.pg_conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute("""
                    SELECT * FROM incidents 
                    WHERE created_at >= NOW() - INTERVAL '%s hours'
                    ORDER BY created_at DESC
                    LIMIT %s
                """, (hours, limit))
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"Failed to get recent alerts: {e}")
            return []
    
    def close(self):
        """Close database connections"""
        if self.pg_conn:
            self.pg_conn.close()
            logger.info("PostgreSQL connection closed")
        
        if self.mongo_client:
            self.mongo_client.close()
            logger.info("MongoDB connection closed")
