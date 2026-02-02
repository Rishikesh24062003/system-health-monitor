#!/usr/bin/env python3
"""
Metrics Collector - Main orchestrator
Runs shell scripts and stores data in databases
"""

import subprocess
import json
import time
import logging
import sys
import os
from datetime import datetime
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.db_manager import DatabaseManager
from scripts.anomaly_detector import AnomalyDetector

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/metrics_collector.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class MetricsCollector:
    """Main metrics collection orchestrator"""
    
    def __init__(self, config_path='config/config.yaml'):
        self.script_dir = Path(__file__).parent
        self.db_manager = DatabaseManager(config_path)
        self.anomaly_detector = AnomalyDetector(self.db_manager)
        self.collection_interval = 60  # seconds
        
    def run_shell_script(self, script_name):
        """Execute a shell script and return JSON output"""
        script_path = self.script_dir / script_name
        
        try:
            result = subprocess.run(
                ['bash', str(script_path)],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                return json.loads(result.stdout)
            else:
                logger.error(f"Script {script_name} failed: {result.stderr}")
                return None
                
        except subprocess.TimeoutExpired:
            logger.error(f"Script {script_name} timed out")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from {script_name}: {e}")
            logger.debug(f"Output was: {result.stdout}")
            return None
        except Exception as e:
            logger.error(f"Error running {script_name}: {e}")
            return None
    
    def collect_metrics(self):
        """Collect all metrics from shell scripts"""
        logger.info("Starting metrics collection cycle")
        
        # Collect system metrics
        system_metrics = self.run_shell_script('collect_metrics.sh')
        if system_metrics:
            logger.info(f"Collected system metrics: CPU={system_metrics['cpu_usage']}%, "
                       f"Memory={system_metrics['memory']['usage_percent']}%")
            self.db_manager.store_system_metrics(system_metrics)
        
        # Collect process information
        process_data = self.run_shell_script('process_monitor.sh')
        if process_data:
            logger.info(f"Collected process data for {len(process_data.get('top_cpu_processes', []))} processes")
            self.db_manager.store_process_data(process_data)
        
        # Collect service health
        service_data = self.run_shell_script('service_health.sh')
        if service_data:
            running_services = sum(1 for s in service_data.get('services', []) if s['status'] == 'running')
            logger.info(f"Collected service data: {running_services} services running")
            self.db_manager.store_service_data(service_data)
        
        # Check for anomalies and trigger alerts
        if system_metrics:
            alerts = self.anomaly_detector.check_thresholds(system_metrics)
            if alerts:
                logger.warning(f"Generated {len(alerts)} alerts")
                for alert in alerts:
                    logger.warning(f"Alert: {alert['metric']} = {alert['value']} (threshold: {alert['threshold']})")
    
    def run_continuous(self):
        """Run metrics collection continuously"""
        logger.info(f"Starting continuous metrics collection (interval: {self.collection_interval}s)")
        
        try:
            while True:
                start_time = time.time()
                
                try:
                    self.collect_metrics()
                except Exception as e:
                    logger.error(f"Error in collection cycle: {e}", exc_info=True)
                
                # Calculate sleep time to maintain consistent interval
                elapsed = time.time() - start_time
                sleep_time = max(0, self.collection_interval - elapsed)
                
                if sleep_time > 0:
                    logger.debug(f"Sleeping for {sleep_time:.2f} seconds")
                    time.sleep(sleep_time)
                else:
                    logger.warning(f"Collection took {elapsed:.2f}s, longer than interval!")
                    
        except KeyboardInterrupt:
            logger.info("Metrics collection stopped by user")
        except Exception as e:
            logger.error(f"Fatal error in metrics collector: {e}", exc_info=True)
        finally:
            self.db_manager.close()


def main():
    """Main entry point"""
    # Make scripts executable
    script_dir = Path(__file__).parent
    for script in ['collect_metrics.sh', 'process_monitor.sh', 'service_health.sh']:
        script_path = script_dir / script
        if script_path.exists():
            os.chmod(script_path, 0o755)
    
    collector = MetricsCollector()
    collector.run_continuous()


if __name__ == '__main__':
    main()
