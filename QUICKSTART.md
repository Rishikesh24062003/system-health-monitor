# Quick Start Guide

Development setup guide for System Health Monitor.

## Prerequisites

- **macOS** or **Linux** (Ubuntu/Debian/CentOS)
- Python 3.8+
- Basic terminal knowledge

## Quick Start (3 Methods)

### Option 1: Demo Mode (Fastest - No Database)

```bash
# Clone and install
git clone https://github.com/Rishikesh24062003/system-health-monitor.git
cd system-health-monitor
pip3 install Flask PyYAML pymongo

# Start Flask app
python3 app/app.py

# Open dashboard
open http://localhost:5001
```

The app automatically uses demo mode with sample data when databases aren't available.

---

### Option 2: Docker Compose (Recommended)

```bash
# Clone
git clone https://github.com/Rishikesh24062003/system-health-monitor.git
cd system-health-monitor

# Start everything
docker-compose up -d

# Open dashboard
open http://localhost:5001
```

This starts PostgreSQL, MongoDB, the web app, and the metrics collector.

---

### Option 3: Full Local Setup

```bash
# Install dependencies
pip3 install -r requirements.txt

# Make scripts executable
chmod +x scripts/*.sh

# Start Flask app
python3 app/app.py &

# Start metrics collector
python3 scripts/metrics_collector.py
```

Dashboard: http://localhost:5001

---

## Testing Shell Scripts

```bash
# Test metrics collection
bash scripts/collect_metrics.sh | python3 -m json.tool

# Test process monitoring  
bash scripts/process_monitor.sh | python3 -m json.tool

# Test service health
bash scripts/service_health.sh | python3 -m json.tool
```

## Running Unit Tests

```bash
pytest tests/ -v
```

All 19 tests should pass.

## API Endpoints

```bash
# Get latest metrics
curl http://localhost:5001/api/metrics/latest

# Get metrics history
curl http://localhost:5001/api/metrics/history?hours=24

# Get recent alerts
curl http://localhost:5001/api/alerts/recent

# Get health status
curl http://localhost:5001/api/health/status
```

## Configuration

Edit `config/config.yaml`:

```yaml
alerts:
  email:
    enabled: true
    smtp_server: smtp.gmail.com
    smtp_port: 587
    sender: your-email@gmail.com
    password: your-app-password
    recipients:
      - admin@example.com
  
  slack:
    enabled: true
    webhook_url: https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

## Test Alert Notifications

```bash
python3 scripts/alert_notifier.py --test
```

## Troubleshooting

### Port 5001 in use
```bash
# Find what's using the port
lsof -i :5001

# Kill the process
kill -9 <PID>
```

### Dashboard shows "No data"
```bash
# Collect metrics manually
python3 -c "
from scripts.metrics_collector import MetricsCollector
collector = MetricsCollector()
collector.collect_metrics()
"
```

### Database connection issues
The app will automatically fall back to demo mode. Check logs:
```bash
tail -f /tmp/metrics_collector.log
```

## Development Workflow

1. Make changes to code
2. Run tests: `pytest tests/ -v`
3. Test manually: `python3 app/app.py`
4. View dashboard: http://localhost:5001

## Docker Commands

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild after changes
docker-compose up -d --build
```

Happy coding! 🚀
