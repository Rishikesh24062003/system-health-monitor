#!/bin/bash

###############################################################################
# System Metrics Collection Script
# Collects CPU, Memory, Disk, and Network metrics
# Compatible with both macOS and Linux
###############################################################################

# Get timestamp
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

# Get hostname
HOSTNAME=$(hostname)

# Detect OS
OS_TYPE=$(uname -s)

if [ "$OS_TYPE" = "Darwin" ]; then
    # ==================== macOS ====================
    
    # CPU Usage (percentage)
    CPU_USAGE=$(ps -A -o %cpu | awk '{s+=$1} END {print s}' | awk '{printf "%.1f", $1}')
    # Cap at 100 per core, normalize
    CPU_CORES=$(sysctl -n hw.ncpu)
    CPU_USAGE=$(echo "$CPU_USAGE $CPU_CORES" | awk '{printf "%.1f", $1/$2}')
    
    # Memory Usage using vm_stat
    PAGE_SIZE=$(pagesize)
    VM_STAT=$(vm_stat)
    PAGES_FREE=$(echo "$VM_STAT" | grep "Pages free" | awk '{print $3}' | tr -d '.')
    PAGES_ACTIVE=$(echo "$VM_STAT" | grep "Pages active" | awk '{print $3}' | tr -d '.')
    PAGES_INACTIVE=$(echo "$VM_STAT" | grep "Pages inactive" | awk '{print $3}' | tr -d '.')
    PAGES_WIRED=$(echo "$VM_STAT" | grep "Pages wired" | awk '{print $4}' | tr -d '.')
    PAGES_COMPRESSED=$(echo "$VM_STAT" | grep "Pages occupied by compressor" | awk '{print $5}' | tr -d '.' 2>/dev/null || echo "0")
    
    MEMORY_TOTAL_BYTES=$(sysctl -n hw.memsize)
    MEMORY_TOTAL=$((MEMORY_TOTAL_BYTES / 1024 / 1024))
    
    MEMORY_USED_PAGES=$((PAGES_ACTIVE + PAGES_WIRED + PAGES_COMPRESSED))
    MEMORY_USED=$((MEMORY_USED_PAGES * PAGE_SIZE / 1024 / 1024))
    MEMORY_USAGE=$(echo "$MEMORY_USED $MEMORY_TOTAL" | awk '{printf "%.2f", ($1/$2)*100}')
    
    # Swap Usage
    SWAP_INFO=$(sysctl -n vm.swapusage 2>/dev/null || echo "total = 0.00M  used = 0.00M  free = 0.00M")
    SWAP_TOTAL=$(echo "$SWAP_INFO" | awk '{print $3}' | tr -d 'M' | awk '{printf "%.0f", $1}')
    SWAP_USED=$(echo "$SWAP_INFO" | awk '{print $6}' | tr -d 'M' | awk '{printf "%.0f", $1}')
    if [ "$SWAP_TOTAL" -gt 0 ] 2>/dev/null; then
        SWAP_USAGE=$(echo "$SWAP_USED $SWAP_TOTAL" | awk '{printf "%.2f", ($1/$2)*100}')
    else
        SWAP_TOTAL=0
        SWAP_USED=0
        SWAP_USAGE=0
    fi
    
    # Disk Usage (root partition)
    DISK_INFO=$(df -h / | tail -1)
    DISK_TOTAL=$(echo "$DISK_INFO" | awk '{print $2}' | sed 's/Gi//' | sed 's/G//')
    DISK_USED=$(echo "$DISK_INFO" | awk '{print $3}' | sed 's/Gi//' | sed 's/G//')
    DISK_USAGE=$(echo "$DISK_INFO" | awk '{print $5}' | sed 's/%//')
    
    # Network Stats (bytes sent and received)
    NETWORK_STATS=$(netstat -ib | grep -E "^en0" | head -1)
    if [ -n "$NETWORK_STATS" ]; then
        NETWORK_RX=$(echo "$NETWORK_STATS" | awk '{print $7}')
        NETWORK_TX=$(echo "$NETWORK_STATS" | awk '{print $10}')
    else
        NETWORK_RX=0
        NETWORK_TX=0
    fi
    
    # Load Average
    LOAD_AVG=$(sysctl -n vm.loadavg | awk '{print $2}')
    
    # Number of processes
    PROCESS_COUNT=$(ps aux | wc -l | tr -d ' ')

else
    # ==================== Linux ====================
    
    # CPU Usage (percentage)
    CPU_USAGE=$(top -bn1 | grep "Cpu(s)" | sed "s/.*, *\([0-9.]*\)%* id.*/\1/" | awk '{print 100 - $1}')
    
    # Memory Usage
    MEMORY_TOTAL=$(free -m | awk 'NR==2{print $2}')
    MEMORY_USED=$(free -m | awk 'NR==2{print $3}')
    MEMORY_USAGE=$(awk "BEGIN {printf \"%.2f\", ($MEMORY_USED/$MEMORY_TOTAL)*100}")
    
    # Swap Usage
    SWAP_TOTAL=$(free -m | awk 'NR==3{print $2}')
    SWAP_USED=$(free -m | awk 'NR==3{print $3}')
    if [ "$SWAP_TOTAL" -gt 0 ]; then
        SWAP_USAGE=$(awk "BEGIN {printf \"%.2f\", ($SWAP_USED/$SWAP_TOTAL)*100}")
    else
        SWAP_USAGE=0
    fi
    
    # Disk Usage (root partition)
    DISK_TOTAL=$(df -h / | awk 'NR==2{print $2}' | sed 's/G//')
    DISK_USED=$(df -h / | awk 'NR==2{print $3}' | sed 's/G//')
    DISK_USAGE=$(df -h / | awk 'NR==2{print $5}' | sed 's/%//')
    
    # Network Stats (bytes sent and received)
    DEFAULT_IFACE=$(ip route | grep default | awk '{print $5}' | head -n1)
    NETWORK_RX=$(cat /sys/class/net/${DEFAULT_IFACE}/statistics/rx_bytes 2>/dev/null || echo 0)
    NETWORK_TX=$(cat /sys/class/net/${DEFAULT_IFACE}/statistics/tx_bytes 2>/dev/null || echo 0)
    
    # Load Average
    LOAD_AVG=$(uptime | awk -F'load average:' '{print $2}' | awk '{print $1}' | sed 's/,//')
    
    # Number of processes
    PROCESS_COUNT=$(ps aux | wc -l)
fi

# Output in JSON format for easy parsing
cat <<EOF
{
  "timestamp": "$TIMESTAMP",
  "hostname": "$HOSTNAME",
  "os_type": "$OS_TYPE",
  "cpu_usage": $CPU_USAGE,
  "memory": {
    "total": $MEMORY_TOTAL,
    "used": $MEMORY_USED,
    "usage_percent": $MEMORY_USAGE
  },
  "swap": {
    "total": $SWAP_TOTAL,
    "used": $SWAP_USED,
    "usage_percent": $SWAP_USAGE
  },
  "disk": {
    "total": "$DISK_TOTAL",
    "used": "$DISK_USED",
    "usage_percent": $DISK_USAGE
  },
  "network": {
    "rx_bytes": $NETWORK_RX,
    "tx_bytes": $NETWORK_TX
  },
  "load_average": $LOAD_AVG,
  "process_count": $PROCESS_COUNT
}
EOF
