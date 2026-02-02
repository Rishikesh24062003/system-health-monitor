# System Health Monitoring Dashboard

A comprehensive automated system health monitoring solution built with Python, Shell scripting, and dual-database architecture (PostgreSQL + MongoDB) for tracking server metrics in real-time.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20macOS-lightgrey.svg)
![Tests](https://img.shields.io/badge/tests-19%20passing-brightgreen.svg)

## 🎯 Features

- **Real-time Monitoring**: Tracks CPU, Memory, Disk, and Network metrics
- **Cross-Platform**: Works on both **Linux** and **macOS**
- **Dual Database Architecture**: 
  - PostgreSQL for structured data (alerts, servers, incidents)
  - MongoDB for time-series metrics (high-volume writes)
- **Smart Alerting**: 
  - Threshold-based detection
  - **Email notifications** (SMTP)
  - **Slack integration** (webhooks)
- **Visual Dashboard**: Interactive web interface with real-time charts
- **Docker Ready**: One-command deployment with Docker Compose
- **Demo Mode**: Run without databases for quick testing
- **Comprehensive Tests**: 19 unit tests with pytest

## 🛠️ Tech Stack

- **Languages**: Python 3.8+, Bash/Shell
- **Databases**: PostgreSQL 12+, MongoDB 4.4+
- **Backend**: Flask 2.0+
- **Frontend**: HTML5, CSS3, JavaScript, Chart.js
- **DevOps**: Docker, Docker Compose
- **Testing**: pytest

## 🚀 Quick Start

### Option 1: Docker (Recommended)

```bash
# Clone and start
git clone https://github.com/Rishikesh24062003/system-health-monitor.git
cd system-health-monitor

# Start all services
docker-compose up -d

# View dashboard
open http://localhost:5001
```

### Option 2: Local Development

```bash
# Clone repository
git clone https://github.com/Rishikesh24062003/system-health-monitor.git
cd system-health-monitor

# Install dependencies
pip3 install -r requirements.txt

# Start Flask app
python3 app/app.py

# In another terminal, collect metrics
python3 scripts/metrics_collector.py

# View dashboard
open http://localhost:5001
```

### Option 3: Demo Mode (No Database Required)

The application automatically enables demo mode when databases are unavailable - perfect for demos and testing!

```bash
pip3 install Flask PyYAML
python3 app/app.py
# Dashboard will show sample data
```

## 📁 Project Structure

```
system-health-monitor/
├── app/                        # Web application
│   ├── app.py                 # Flask application
│   ├── static/                # CSS, JS files
│   └── templates/             # HTML templates
├── scripts/                    # Data collection scripts
│   ├── collect_metrics.sh     # System metrics (macOS/Linux)
│   ├── process_monitor.sh     # Process monitoring
│   ├── service_health.sh      # Service status checks
│   ├── metrics_collector.py   # Python orchestrator
│   ├── anomaly_detector.py    # Alert detection
│   ├── alert_notifier.py      # Email/Slack notifications
│   └── db_manager.py          # Database operations
├── database/                   # Database schemas
│   ├── postgres_schema.sql    # PostgreSQL tables
│   └── mongo_collections.py   # MongoDB setup
├── config/                     # Configuration files
│   └── config.yaml            # Main config
├── tests/                      # Unit tests
│   └── test_health_monitor.py # pytest tests
├── docker-compose.yml         # Docker orchestration
├── Dockerfile                 # Container image
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

## 🔔 Alert Configuration

### Email Notifications

Edit `config/config.yaml`:

```yaml
alerts:
  email:
    enabled: true
    smtp_server: smtp.gmail.com
    smtp_port: 587
    sender: your-email@gmail.com
    password: your-app-password  # Use Gmail app password
    recipients:
      - admin@example.com
      - ops-team@example.com
```

### Slack Notifications

```yaml
alerts:
  slack:
    enabled: true
    webhook_url: https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

### Test Alerts

```bash
python3 scripts/alert_notifier.py --test
```

## 🧪 Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=scripts --cov=app

# Run specific test class
pytest tests/test_health_monitor.py::TestShellScripts -v
```

**Current Status: 19/19 tests passing ✅**

## 📊 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Dashboard UI |
| `/api/metrics/latest` | GET | Latest metrics |
| `/api/metrics/history` | GET | Historical data |
| `/api/alerts/recent` | GET | Recent alerts |
| `/api/health/status` | GET | System health status |
| `/api/stats/summary` | GET | 24h statistics |

## 📈 Monitoring Metrics

| Metric | Description | Collection Frequency |
|--------|-------------|---------------------|
| CPU Usage | Overall CPU utilization % | 60 seconds |
| Memory Usage | RAM utilization % | 60 seconds |
| Disk Usage | Disk space utilization % | 60 seconds |
| Network I/O | Bytes sent/received | 60 seconds |
| Process Stats | Top 10 processes by CPU/Memory | 60 seconds |
| Service Status | Service states (launchd/systemd) | 60 seconds |

## 🐛 Troubleshooting

### Port 5000 in Use (macOS)

macOS uses port 5000 for AirPlay. The app runs on **port 5001** by default.

### Metrics Not Collecting

```bash
# Test shell script
bash scripts/collect_metrics.sh | python3 -m json.tool

# Check Python collector
python3 scripts/metrics_collector.py
```

### Database Connection Issues

The app automatically falls back to demo mode. To use real databases:

```bash
# Start with Docker
docker-compose up -d postgres mongodb
```

## 🐳 Docker Commands

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f web

# Stop services
docker-compose down

# Rebuild after changes
docker-compose up -d --build
```

## 📝 Configuration Options

```yaml
# config/config.yaml

monitoring:
  collection_interval: 60  # seconds
  retention_days: 30       # days to keep data

alerts:
  thresholds:
    cpu_warning: 80
    cpu_critical: 95
    memory_warning: 85
    memory_critical: 95
    disk_warning: 85
    disk_critical: 95

web:
  host: 0.0.0.0
  port: 5001
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Run tests (`pytest tests/ -v`)
4. Commit changes (`git commit -m 'Add amazing feature'`)
5. Push to branch (`git push origin feature/amazing-feature`)
6. Open Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 👨‍💻 Author

**Rishikesh Mishra**

## 🙏 Acknowledgments

- Built as part of Application Reliability Engineer role preparation
- Inspired by modern SRE practices and monitoring tools
- Uses industry-standard tools and best practices

---

**⭐ If you find this project useful, please consider giving it a star!**
