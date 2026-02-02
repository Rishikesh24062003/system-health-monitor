#!/bin/bash

###############################################################################
# Process Monitor Script
# Collects top 10 processes by CPU and Memory usage
# Compatible with both macOS and Linux
###############################################################################

TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
HOSTNAME=$(hostname)
OS_TYPE=$(uname -s)

echo "{"
echo "  \"timestamp\": \"$TIMESTAMP\","
echo "  \"hostname\": \"$HOSTNAME\","
echo "  \"os_type\": \"$OS_TYPE\","

# Top 10 CPU consuming processes
echo "  \"top_cpu_processes\": ["

if [ "$OS_TYPE" = "Darwin" ]; then
    # macOS version
    ps -Acro pid,user,%cpu,%mem,comm | head -11 | tail -10 | awk 'BEGIN {first=1} {
        if (!first) printf ",\n"
        first=0
        gsub(/"/, "\\\"", $5)
        printf "    {\"pid\": \"%s\", \"user\": \"%s\", \"cpu\": \"%s\", \"mem\": \"%s\", \"command\": \"%s\"}", $1, $2, $3, $4, $5
    }'
else
    # Linux version
    ps aux --sort=-%cpu | awk 'NR>1 && NR<=11 {
        gsub(/"/, "\\\"", $11)
        printf "    {\"pid\": \"%s\", \"user\": \"%s\", \"cpu\": \"%s\", \"mem\": \"%s\", \"command\": \"%s\"}", $2, $1, $3, $4, $11
        if (NR < 11) printf ","
        printf "\n"
    }'
fi

echo ""
echo "  ],"

# Top 10 Memory consuming processes
echo "  \"top_mem_processes\": ["

if [ "$OS_TYPE" = "Darwin" ]; then
    # macOS version
    ps -Amro pid,user,%cpu,%mem,comm | head -11 | tail -10 | awk 'BEGIN {first=1} {
        if (!first) printf ",\n"
        first=0
        gsub(/"/, "\\\"", $5)
        printf "    {\"pid\": \"%s\", \"user\": \"%s\", \"cpu\": \"%s\", \"mem\": \"%s\", \"command\": \"%s\"}", $1, $2, $3, $4, $5
    }'
else
    # Linux version
    ps aux --sort=-%mem | awk 'NR>1 && NR<=11 {
        gsub(/"/, "\\\"", $11)
        printf "    {\"pid\": \"%s\", \"user\": \"%s\", \"cpu\": \"%s\", \"mem\": \"%s\", \"command\": \"%s\"}", $2, $1, $3, $4, $11
        if (NR < 11) printf ","
        printf "\n"
    }'
fi

echo ""
echo "  ]"
echo "}"
