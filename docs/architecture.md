# System Health Monitor - Architecture Documentation

## Overview

The System Health Monitor is a comprehensive monitoring solution designed for tracking server health metrics in real-time on **Linux** and **macOS**. It uses a dual-database architecture combining PostgreSQL for structured data and MongoDB for time-series metrics.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     System Health Monitor                    │
└─────────────────────────────────────────────────────────────┘

┌──────────────────┐         ┌──────────────────┐
│  Shell Scripts   │────────▶│  Python Layer    │
│  - collect_*.sh  │         │  - Orchestrator  │
│  - process_*.sh  │         │  - DB Manager    │
│  - service_*.sh  │         │  - Anomaly Det.  │
└──────────────────┘         └────────┬─────────┘
                                      │
                    ┌─────────────────┴─────────────────┐
                    │                                   │
          ┌─────────▼─────────┐             ┌──────────▼──────────┐
          │   PostgreSQL      │             │     MongoDB         │
          │  - Servers        │             │  - system_metrics   │
          │  - Alert Rules    │             │  - process_snapshots│
          │  - Incidents      │             │  - service_logs     │
          └───────────────────┘             └─────────────────────┘
                    │                                   │
                    └─────────────────┬─────────────────┘
                                      │
                              ┌───────▼────────┐
                              │  Flask Web App │
                              │  - REST API    │
                              │  - Dashboard   │
                              └───────┬────────┘
                                      │
                              ┌───────▼────────┐
                              │  Web Browser   │
                              │  - Charts      │
                              │  - Alerts      │
                              │  - Real-time   │
                              └────────────────┘
```

## Components

### 1. Data Collection Layer

#### Shell Scripts
- **collect_metrics.sh**: Collects system-level metrics
  - CPU usage via `top` command
  - Memory usage via `free` command
  - Disk usage via `df` command
  - Network statistics from `/sys/class/net`
  - Load average from `uptime`
  
- **process_monitor.sh**: Monitors running processes
  - Top CPU-consuming processes
  - Top memory-consuming processes
  - Process counts and states
  
- **service_health.sh**: Checks service status
  - systemd service states
  - Service uptime information
  - Service availability checks

#### Python Orchestrator
- **metrics_collector.py**: Main orchestration script
  - Executes shell scripts every 60 seconds
  - Parses JSON output from scripts
  - Coordinates database storage
  - Runs continuously as a daemon

### 2. Database Layer

#### PostgreSQL (Structured Data)
Used for data that requires ACID properties and relational queries:

**Tables:**
1. `servers`: Server metadata and configuration
2. `alert_rules`: Alert threshold definitions
3. `incidents`: Historical alert records
4. `alert_notifications`: Notification delivery tracking

**Key Features:**
- ACID compliance for critical data
- Complex queries and joins
- Integrity constraints
- Indexed for performance

#### MongoDB (Time-Series Data)
Used for high-volume metrics that don't require relations:

**Collections:**
1. `system_metrics`: CPU, memory, disk, network data
2. `process_snapshots`: Process-level resource usage
3. `service_logs`: Service health check results

**Key Features:**
- High write throughput
- Flexible schema for evolving metrics
- TTL indexes for automatic data cleanup
- Efficient time-based queries

### 3. Analysis Layer

#### Database Manager (db_manager.py)
- Maintains connections to both databases
- Provides unified interface for data operations
- Handles connection pooling and retries
- Implements data access patterns

#### Anomaly Detector (anomaly_detector.py)
- Threshold-based alerting system
- Configurable alert rules
- Severity classification (info, warning, critical)
- Alert generation and storage
- Health status determination

### 4. Presentation Layer

#### Flask Web Application (app.py)
**REST API Endpoints:**
- `GET /api/metrics/latest`: Latest system metrics
- `GET /api/metrics/history`: Historical metrics data
- `GET /api/alerts/recent`: Recent alert history
- `GET /api/health/status`: Overall system health
- `GET /api/stats/summary`: Statistical summary

#### Web Dashboard
**Features:**
- Real-time metrics display (30s auto-refresh)
- Interactive charts (Chart.js)
- Health status cards with color coding
- Alert history panel
- System information display
- Responsive design for mobile/desktop

## Data Flow

### Metrics Collection Flow
```
1. Cron/Timer triggers metrics_collector.py
2. Python script executes shell scripts
3. Shell scripts gather system metrics
4. Python parses JSON output
5. Data stored in MongoDB (metrics)
6. Anomaly detector checks thresholds
7. If threshold exceeded, alert stored in PostgreSQL
8. Dashboard polls API for updates
9. User views real-time data
```

### Alert Flow
```
1. Anomaly detector evaluates metrics
2. Compares against alert_rules table
3. If threshold violated:
   a. Creates incident record in PostgreSQL
   b. Calculates severity level
   c. Logs alert details
   d. (Optional) Sends email notification
4. Dashboard displays active alerts
5. User acknowledges/resolves alert
```

## Technology Stack

### Backend
- **Python 3.8+**: Core application logic
- **Flask 2.0+**: Web framework and REST API
- **Bash/Shell**: System-level data collection
- **psycopg2**: PostgreSQL database adapter
- **pymongo**: MongoDB database driver

### Frontend
- **HTML5/CSS3**: Structure and styling
- **JavaScript (Vanilla)**: Client-side logic
- **Chart.js 4.x**: Data visualization

### Databases
- **PostgreSQL 12+**: Relational database
- **MongoDB 4.4+**: Document database

### Operating System
- **macOS**: 10.15+ (Catalina and later)
- **Linux**: Ubuntu 20.04+ / CentOS 7+ / Debian 10+

## Deployment Architecture

### Single Server Deployment
```
┌─────────────────────────────────────────┐
│         Linux Server (Monitored)        │
│                                         │
│  ┌──────────────────────────────────┐  │
│  │   Metrics Collector (Background) │  │
│  └──────────────────────────────────┘  │
│                                         │
│  ┌──────────────────────────────────┐  │
│  │   PostgreSQL + MongoDB           │  │
│  └──────────────────────────────────┘  │
│                                         │
│  ┌──────────────────────────────────┐  │
│  │   Flask Web App (Port 5001)      │  │
│  └──────────────────────────────────┘  │
└─────────────────────────────────────────┘
```

### Multi-Server Deployment (Future Enhancement)
```
┌──────────────────┐   ┌──────────────────┐   ┌──────────────────┐
│   Server 1       │   │   Server 2       │   │   Server N       │
│   (Agent)        │   │   (Agent)        │   │   (Agent)        │
└────────┬─────────┘   └────────┬─────────┘   └────────┬─────────┘
         │                      │                       │
         └──────────────────────┼───────────────────────┘
                                │
                    ┌───────────▼────────────┐
                    │  Central Monitor Node  │
                    │  - Dashboard           │
                    │  - Databases           │
                    │  - API                 │
                    └────────────────────────┘
```

## Scalability Considerations

### Current Limitations
- Monitors single server locally
- Direct database connections (no connection pooling)
- In-memory processing (no queue system)
- Single-threaded collection

### Scale-Out Approach
1. **Agent-Based Architecture**
   - Deploy lightweight agents on each server
   - Central collector aggregates data
   - Message queue (RabbitMQ/Redis) for data transport

2. **Database Scaling**
   - PostgreSQL: Read replicas for dashboard queries
   - MongoDB: Sharding for time-series data

3. **Load Balancing**
   - Multiple Flask instances behind nginx
   - Session management with Redis

## Performance Characteristics

### Collection Overhead
- CPU: < 1% average
- Memory: ~50-100 MB
- Disk I/O: Minimal (MongoDB handles buffering)
- Network: Local only (no external calls)

### Data Volume
- Metrics per collection: 1 document (~2 KB)
- Collections per hour: 60
- Daily storage: ~2.8 MB per server
- 30-day retention: ~84 MB per server

### Query Performance
- Latest metrics: < 50ms (MongoDB indexed)
- Historical 24h: < 200ms (time-based index)
- Alert queries: < 100ms (PostgreSQL indexed)

## Security Considerations

### Database Security
- PostgreSQL: Password authentication required
- MongoDB: Local-only connections by default
- Credentials in config file (should be environment variables)

### Web Security
- Flask secret key required for sessions
- No authentication implemented (add in production)
- API exposed on all interfaces (0.0.0.0)

### Recommendations for Production
1. Add authentication (OAuth2, JWT)
2. Use HTTPS (SSL/TLS certificates)
3. Implement RBAC (Role-Based Access Control)
4. Move credentials to environment variables
5. Enable PostgreSQL SSL connections
6. Configure MongoDB authentication
7. Add rate limiting on API endpoints
8. Implement CSRF protection

## Monitoring the Monitor

### Self-Health Checks
- Collection process watchdog
- Database connection health
- Disk space monitoring for logs
- Service restart mechanisms

### Alerting on Failures
- Monitor service status via systemd
- Log aggregation for error tracking
- External monitoring (Nagios, Zabbix) recommended

## Future Enhancements

1. **Multi-Server Support**
   - Agent-based deployment
   - Central aggregation dashboard

2. **Alerting (Implemented!)**
   - Email notifications (SMTP) ✅
   - Slack integration ✅
   - PagerDuty integration
   - Alert escalation policies

3. **Machine Learning**
   - Anomaly detection (statistical models)
   - Predictive alerting
   - Capacity planning

4. **Enhanced Metrics**
   - Application-level metrics
   - Custom metric collectors
   - Log aggregation and parsing
   - Distributed tracing

5. **Better Visualization**
   - Custom dashboards
   - Grafana integration
   - Mobile app
   - Export to PDF/Excel

## Maintenance

### Regular Tasks
1. **Database Maintenance**
   - PostgreSQL VACUUM
   - MongoDB index optimization
   - Backup and restore procedures

2. **Log Rotation**
   - Application logs rotation
   - Database query logs cleanup

3. **Updates**
   - Python dependency updates
   - Security patches
   - Database version upgrades

### Backup Strategy
1. PostgreSQL: Daily pg_dump
2. MongoDB: mongodump for collections
3. Configuration files: Version control (Git)
4. Retention: 30 days of backups

## Troubleshooting Guide

### Common Issues

1. **Metrics not collecting**
   - Check if collector service is running
   - Verify database connections
   - Check script permissions
   - Review logs in `/tmp/metrics_collector.log`

2. **Dashboard not loading**
   - Verify Flask service is running
   - Check port 5001 availability
   - Ensure firewall rules allow access
   - Check database connectivity

3. **High resource usage**
   - Adjust collection interval in config
   - Enable MongoDB TTL for old data cleanup
   - Optimize PostgreSQL queries with EXPLAIN

4. **Alerts not triggering**
   - Verify alert_rules in PostgreSQL
   - Check threshold values
   - Ensure anomaly detector is running
   - Review detector logs

## Contact & Support

For issues, enhancements, or questions:
- GitHub Issues: Open an issue on the repository
- Documentation: README.md

---

**Version**: 1.1  
**Last Updated**: 2026  
**Author**: Rishikesh Mishra
