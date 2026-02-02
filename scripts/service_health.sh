#!/bin/bash

###############################################################################
# Service Health Check Script
# Checks status of critical system services
# Compatible with both macOS and Linux
###############################################################################

TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
HOSTNAME=$(hostname)
OS_TYPE=$(uname -s)

echo "{"
echo "  \"timestamp\": \"$TIMESTAMP\","
echo "  \"hostname\": \"$HOSTNAME\","
echo "  \"os_type\": \"$OS_TYPE\","
echo "  \"services\": ["

first=true

if [ "$OS_TYPE" = "Darwin" ]; then
    # macOS - Check common launchd services
    SERVICES=("com.apple.sshd" "com.apple.cron" "org.postgresql.postgres" "homebrew.mxcl.mongodb-community")
    DISPLAY_NAMES=("sshd" "cron" "postgresql" "mongodb")
    
    for i in "${!SERVICES[@]}"; do
        service="${SERVICES[$i]}"
        display_name="${DISPLAY_NAMES[$i]}"
        
        if [ "$first" = false ]; then
            echo "    ,"
        fi
        first=false
        
        # Check if service is loaded/running
        if launchctl list 2>/dev/null | grep -q "$service"; then
            status="running"
            uptime="Active"
        elif [ -f "/Library/LaunchDaemons/${service}.plist" ] || [ -f "/Library/LaunchAgents/${service}.plist" ] || [ -f "$HOME/Library/LaunchAgents/${service}.plist" ]; then
            status="stopped"
            uptime="N/A"
        else
            status="not_installed"
            uptime="N/A"
        fi
        
        echo -n "    {\"name\": \"$display_name\", \"status\": \"$status\", \"uptime\": \"$uptime\"}"
    done
    
else
    # Linux - Check systemd services
    SERVICES=("sshd" "cron" "postgresql" "mongod")
    
    for service in "${SERVICES[@]}"; do
        if [ "$first" = false ]; then
            echo "    ,"
        fi
        first=false
        
        # Check if service exists and get status
        if systemctl list-unit-files 2>/dev/null | grep -q "^${service}.service"; then
            if systemctl is-active --quiet "$service" 2>/dev/null; then
                status="running"
                uptime=$(systemctl show "$service" --property=ActiveEnterTimestamp --value 2>/dev/null || echo "N/A")
            elif systemctl is-enabled --quiet "$service" 2>/dev/null; then
                status="stopped"
                uptime="N/A"
            else
                status="disabled"
                uptime="N/A"
            fi
        else
            status="not_installed"
            uptime="N/A"
        fi
        
        echo -n "    {\"name\": \"$service\", \"status\": \"$status\", \"uptime\": \"$uptime\"}"
    done
fi

echo ""
echo "  ]"
echo "}"
