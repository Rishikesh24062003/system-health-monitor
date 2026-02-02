#!/bin/bash

###############################################################################
# System Health Monitor - Automated Setup Script
# This script installs and configures all dependencies
###############################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Print functions
print_header() {
    echo -e "${BLUE}======================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}======================================${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ $1${NC}"
}

# Check if running as root
check_root() {
    if [ "$EUID" -ne 0 ]; then
        print_error "Please run this script as root or with sudo"
        exit 1
    fi
}

# Detect OS
detect_os() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        OS=$ID
        VERSION=$VERSION_ID
    else
        print_error "Cannot detect operating system"
        exit 1
    fi
    print_info "Detected OS: $OS $VERSION"
}

# Install system dependencies
install_system_dependencies() {
    print_header "Installing System Dependencies"
    
    if [ "$OS" = "ubuntu" ] || [ "$OS" = "debian" ]; then
        apt-get update
        apt-get install -y \
            python3 \
            python3-pip \
            python3-venv \
            postgresql \
            postgresql-contrib \
            mongodb \
            git \
            curl \
            sysstat \
            net-tools
        print_success "System dependencies installed (Debian/Ubuntu)"
        
    elif [ "$OS" = "centos" ] || [ "$OS" = "rhel" ] || [ "$OS" = "fedora" ]; then
        yum install -y \
            python3 \
            python3-pip \
            postgresql-server \
            postgresql-contrib \
            mongodb \
            git \
            curl \
            sysstat \
            net-tools
        print_success "System dependencies installed (CentOS/RHEL/Fedora)"
    else
        print_warning "Unsupported OS. Please install dependencies manually."
    fi
}

# Setup PostgreSQL
setup_postgresql() {
    print_header "Setting up PostgreSQL"
    
    # Initialize PostgreSQL (for CentOS/RHEL)
    if [ "$OS" = "centos" ] || [ "$OS" = "rhel" ]; then
        postgresql-setup --initdb || true
    fi
    
    # Start PostgreSQL
    systemctl start postgresql
    systemctl enable postgresql
    
    # Create database and user
    sudo -u postgres psql << EOF
CREATE DATABASE health_monitor;
CREATE USER monitor_user WITH PASSWORD 'monitor_pass';
GRANT ALL PRIVILEGES ON DATABASE health_monitor TO monitor_user;
\q
EOF
    
    # Run schema script
    sudo -u postgres psql -d health_monitor -f database/postgres_schema.sql
    
    print_success "PostgreSQL setup completed"
}

# Setup MongoDB
setup_mongodb() {
    print_header "Setting up MongoDB"
    
    # Start MongoDB
    systemctl start mongod || systemctl start mongodb
    systemctl enable mongod || systemctl enable mongodb
    
    # Run MongoDB setup script
    python3 database/mongo_collections.py
    
    print_success "MongoDB setup completed"
}

# Install Python dependencies
install_python_dependencies() {
    print_header "Installing Python Dependencies"
    
    # Upgrade pip
    python3 -m pip install --upgrade pip
    
    # Install requirements
    python3 -m pip install -r requirements.txt --break-system-packages
    
    print_success "Python dependencies installed"
}

# Make scripts executable
setup_scripts() {
    print_header "Setting up Scripts"
    
    chmod +x scripts/*.sh
    chmod +x scripts/*.py
    chmod +x database/*.py
    chmod +x app/*.py
    
    print_success "Scripts made executable"
}

# Create systemd services
create_systemd_services() {
    print_header "Creating Systemd Services"
    
    # Metrics collector service
    cat > /etc/systemd/system/health-monitor-collector.service << EOF
[Unit]
Description=System Health Monitor - Metrics Collector
After=network.target postgresql.service mongod.service

[Service]
Type=simple
User=root
WorkingDirectory=$(pwd)
ExecStart=/usr/bin/python3 $(pwd)/scripts/metrics_collector.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

    # Web dashboard service
    cat > /etc/systemd/system/health-monitor-web.service << EOF
[Unit]
Description=System Health Monitor - Web Dashboard
After=network.target postgresql.service mongod.service

[Service]
Type=simple
User=root
WorkingDirectory=$(pwd)
ExecStart=/usr/bin/python3 $(pwd)/app/app.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

    # Reload systemd
    systemctl daemon-reload
    
    print_success "Systemd services created"
}

# Start services
start_services() {
    print_header "Starting Services"
    
    systemctl start health-monitor-collector
    systemctl enable health-monitor-collector
    print_success "Metrics collector service started"
    
    systemctl start health-monitor-web
    systemctl enable health-monitor-web
    print_success "Web dashboard service started"
}

# Configure firewall
configure_firewall() {
    print_header "Configuring Firewall"
    
    if command -v ufw &> /dev/null; then
        ufw allow 5001/tcp
        print_success "Firewall configured (UFW)"
    elif command -v firewall-cmd &> /dev/null; then
        firewall-cmd --permanent --add-port=5001/tcp
        firewall-cmd --reload
        print_success "Firewall configured (firewalld)"
    else
        print_warning "No firewall detected. Please configure manually if needed."
    fi
}

# Print completion message
print_completion() {
    print_header "Installation Complete!"
    echo ""
    print_success "System Health Monitor has been installed successfully!"
    echo ""
    print_info "Services Status:"
    systemctl status health-monitor-collector --no-pager | head -5
    systemctl status health-monitor-web --no-pager | head -5
    echo ""
    print_info "Dashboard URL: http://localhost:5001"
    print_info "Or: http://$(hostname -I | awk '{print $1}'):5001"
    echo ""
    print_info "Useful Commands:"
    echo "  - View collector logs: journalctl -u health-monitor-collector -f"
    echo "  - View web logs: journalctl -u health-monitor-web -f"
    echo "  - Restart services: systemctl restart health-monitor-{collector,web}"
    echo "  - Stop services: systemctl stop health-monitor-{collector,web}"
    echo ""
    print_info "Configuration file: config/config.yaml"
    echo ""
}

# Main installation flow
main() {
    print_header "System Health Monitor - Setup"
    
    check_root
    detect_os
    
    install_system_dependencies
    setup_postgresql
    setup_mongodb
    install_python_dependencies
    setup_scripts
    create_systemd_services
    start_services
    configure_firewall
    
    print_completion
}

# Run main function
main
