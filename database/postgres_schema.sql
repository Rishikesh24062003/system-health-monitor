-- PostgreSQL Schema for System Health Monitor
-- Database: health_monitor

-- Create database (run as postgres superuser)
-- CREATE DATABASE health_monitor;
-- CREATE USER monitor_user WITH PASSWORD 'monitor_pass';
-- GRANT ALL PRIVILEGES ON DATABASE health_monitor TO monitor_user;

\c health_monitor;

-- Servers table: stores server metadata
CREATE TABLE IF NOT EXISTS servers (
    id SERIAL PRIMARY KEY,
    hostname VARCHAR(255) UNIQUE NOT NULL,
    ip_address INET,
    os_type VARCHAR(50),
    os_version VARCHAR(100),
    location VARCHAR(100),
    description TEXT,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Alert rules table: defines threshold-based alert conditions
CREATE TABLE IF NOT EXISTS alert_rules (
    id SERIAL PRIMARY KEY,
    metric_name VARCHAR(100) NOT NULL,
    threshold DECIMAL(10, 2) NOT NULL,
    comparison VARCHAR(20) NOT NULL CHECK (comparison IN ('greater', 'less', 'equal')),
    severity VARCHAR(20) DEFAULT 'warning' CHECK (severity IN ('info', 'warning', 'critical')),
    enabled BOOLEAN DEFAULT true,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Incidents table: stores alert history
CREATE TABLE IF NOT EXISTS incidents (
    id SERIAL PRIMARY KEY,
    hostname VARCHAR(255) NOT NULL,
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL(10, 2) NOT NULL,
    threshold_value DECIMAL(10, 2) NOT NULL,
    severity VARCHAR(20) DEFAULT 'warning',
    message TEXT,
    acknowledged BOOLEAN DEFAULT false,
    acknowledged_by VARCHAR(100),
    acknowledged_at TIMESTAMP,
    resolved BOOLEAN DEFAULT false,
    resolved_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Alert notifications table: tracks notification delivery
CREATE TABLE IF NOT EXISTS alert_notifications (
    id SERIAL PRIMARY KEY,
    incident_id INTEGER REFERENCES incidents(id),
    notification_type VARCHAR(50) NOT NULL, -- email, slack, webhook
    recipient VARCHAR(255) NOT NULL,
    status VARCHAR(50) DEFAULT 'pending', -- pending, sent, failed
    sent_at TIMESTAMP,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_incidents_hostname ON incidents(hostname);
CREATE INDEX IF NOT EXISTS idx_incidents_created_at ON incidents(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_incidents_severity ON incidents(severity);
CREATE INDEX IF NOT EXISTS idx_incidents_acknowledged ON incidents(acknowledged);
CREATE INDEX IF NOT EXISTS idx_alert_rules_enabled ON alert_rules(enabled);

-- Insert default server entry
INSERT INTO servers (hostname, description, is_active)
VALUES ('localhost', 'Local monitoring server', true)
ON CONFLICT (hostname) DO NOTHING;

-- Insert default alert rules
INSERT INTO alert_rules (metric_name, threshold, comparison, severity, description) VALUES
('cpu_usage', 80.0, 'greater', 'warning', 'CPU usage exceeds 80%'),
('cpu_usage', 95.0, 'greater', 'critical', 'CPU usage exceeds 95%'),
('memory_usage', 85.0, 'greater', 'warning', 'Memory usage exceeds 85%'),
('memory_usage', 95.0, 'greater', 'critical', 'Memory usage exceeds 95%'),
('disk_usage', 85.0, 'greater', 'warning', 'Disk usage exceeds 85%'),
('disk_usage', 95.0, 'greater', 'critical', 'Disk usage exceeds 95%'),
('swap_usage', 75.0, 'greater', 'warning', 'Swap usage exceeds 75%')
ON CONFLICT DO NOTHING;

-- Grant permissions to monitor_user
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO monitor_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO monitor_user;

-- Create updated_at trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers for updated_at
CREATE TRIGGER update_servers_updated_at BEFORE UPDATE ON servers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_alert_rules_updated_at BEFORE UPDATE ON alert_rules
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- View for recent critical alerts
CREATE OR REPLACE VIEW recent_critical_alerts AS
SELECT 
    i.id,
    i.hostname,
    i.metric_name,
    i.metric_value,
    i.threshold_value,
    i.message,
    i.acknowledged,
    i.created_at
FROM incidents i
WHERE i.severity = 'critical'
    AND i.created_at >= NOW() - INTERVAL '24 hours'
    AND i.resolved = false
ORDER BY i.created_at DESC;

-- View for server health summary
CREATE OR REPLACE VIEW server_health_summary AS
SELECT 
    s.hostname,
    s.is_active,
    COUNT(CASE WHEN i.severity = 'critical' AND i.created_at >= NOW() - INTERVAL '1 hour' THEN 1 END) as critical_alerts_1h,
    COUNT(CASE WHEN i.severity = 'warning' AND i.created_at >= NOW() - INTERVAL '1 hour' THEN 1 END) as warning_alerts_1h,
    MAX(i.created_at) as last_alert
FROM servers s
LEFT JOIN incidents i ON s.hostname = i.hostname
GROUP BY s.hostname, s.is_active;

COMMENT ON TABLE servers IS 'Server metadata and configuration';
COMMENT ON TABLE alert_rules IS 'Alert threshold definitions';
COMMENT ON TABLE incidents IS 'Historical alert records';
COMMENT ON TABLE alert_notifications IS 'Notification delivery tracking';
