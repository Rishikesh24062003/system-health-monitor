# System Health Monitor - Docker Image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies for shell scripts
RUN apt-get update && apt-get install -y --no-install-recommends \
    procps \
    net-tools \
    iproute2 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Make shell scripts executable
RUN chmod +x scripts/*.sh

# Expose Flask port
EXPOSE 5001

# Environment variables
ENV FLASK_APP=app/app.py
ENV FLASK_ENV=production
ENV PYTHONUNBUFFERED=1

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5001/api/health/status || exit 1

# Run the Flask application
CMD ["python3", "app/app.py"]
