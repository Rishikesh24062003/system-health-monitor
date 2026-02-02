#!/usr/bin/env python3
"""
MongoDB Collections Setup
Creates collections and indexes for time-series data
"""

from pymongo import MongoClient, ASCENDING, DESCENDING
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def setup_mongodb(host='localhost', port=27017, database='metrics_db'):
    """Setup MongoDB collections and indexes"""
    
    try:
        # Connect to MongoDB
        client = MongoClient(f'mongodb://{host}:{port}/', serverSelectionTimeoutMS=5000)
        db = client[database]
        
        logger.info(f"Connected to MongoDB at {host}:{port}")
        
        # System Metrics Collection
        if 'system_metrics' not in db.list_collection_names():
            db.create_collection('system_metrics')
            logger.info("Created 'system_metrics' collection")
        
        system_metrics = db['system_metrics']
        
        # Create indexes for system_metrics
        system_metrics.create_index([('hostname', ASCENDING), ('collected_at', DESCENDING)])
        system_metrics.create_index([('collected_at', DESCENDING)])
        system_metrics.create_index([('hostname', ASCENDING)])
        logger.info("Created indexes for 'system_metrics'")
        
        # Process Snapshots Collection
        if 'process_snapshots' not in db.list_collection_names():
            db.create_collection('process_snapshots')
            logger.info("Created 'process_snapshots' collection")
        
        process_snapshots = db['process_snapshots']
        process_snapshots.create_index([('hostname', ASCENDING), ('collected_at', DESCENDING)])
        process_snapshots.create_index([('collected_at', DESCENDING)])
        logger.info("Created indexes for 'process_snapshots'")
        
        # Service Logs Collection
        if 'service_logs' not in db.list_collection_names():
            db.create_collection('service_logs')
            logger.info("Created 'service_logs' collection")
        
        service_logs = db['service_logs']
        service_logs.create_index([('hostname', ASCENDING), ('collected_at', DESCENDING)])
        service_logs.create_index([('collected_at', DESCENDING)])
        service_logs.create_index([('services.name', ASCENDING)])
        logger.info("Created indexes for 'service_logs'")
        
        # Insert sample data for testing (optional)
        sample_data = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'hostname': 'localhost',
            'cpu_usage': 25.5,
            'memory': {
                'total': 8192,
                'used': 4096,
                'usage_percent': 50.0
            },
            'disk': {
                'total': '100G',
                'used': '40G',
                'usage_percent': 40.0
            },
            'network': {
                'rx_bytes': 1000000,
                'tx_bytes': 500000
            },
            'collected_at': datetime.now()
        }
        
        # Check if collection is empty before inserting sample
        if system_metrics.count_documents({}) == 0:
            system_metrics.insert_one(sample_data)
            logger.info("Inserted sample data into 'system_metrics'")
        
        # Setup TTL index for automatic data cleanup (optional - keeps data for 30 days)
        system_metrics.create_index(
            'collected_at',
            expireAfterSeconds=30 * 24 * 60 * 60  # 30 days
        )
        process_snapshots.create_index(
            'collected_at',
            expireAfterSeconds=7 * 24 * 60 * 60  # 7 days
        )
        service_logs.create_index(
            'collected_at',
            expireAfterSeconds=7 * 24 * 60 * 60  # 7 days
        )
        logger.info("Created TTL indexes for automatic data cleanup")
        
        logger.info("MongoDB setup completed successfully!")
        
        # Print collection stats
        print("\n=== MongoDB Collections ===")
        for collection_name in ['system_metrics', 'process_snapshots', 'service_logs']:
            count = db[collection_name].count_documents({})
            print(f"{collection_name}: {count} documents")
        
        client.close()
        return True
        
    except Exception as e:
        logger.error(f"Error setting up MongoDB: {e}")
        return False


if __name__ == '__main__':
    import sys
    
    host = sys.argv[1] if len(sys.argv) > 1 else 'localhost'
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 27017
    database = sys.argv[3] if len(sys.argv) > 3 else 'metrics_db'
    
    print(f"Setting up MongoDB at {host}:{port}, database: {database}")
    success = setup_mongodb(host, port, database)
    
    if success:
        print("\n✓ MongoDB setup completed successfully!")
        sys.exit(0)
    else:
        print("\n✗ MongoDB setup failed!")
        sys.exit(1)
