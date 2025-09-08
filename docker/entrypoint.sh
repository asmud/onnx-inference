#!/bin/bash
# =============================================================================
# ONNX Inference API - Docker Entrypoint Script
# Enterprise-grade container initialization with health checks and signal handling
# =============================================================================

set -e  # Exit on any error

# =============================================================================
# Configuration & Environment Variables
# =============================================================================

# Default values
export API_HOST="${API_HOST:-0.0.0.0}"
export API_PORT="${API_PORT:-8000}"
export API_WORKERS="${API_WORKERS:-0}"
export LOG_LEVEL="${LOG_LEVEL:-INFO}"
export LOG_FORMAT="${LOG_FORMAT:-json}"
export MODEL_DEVICE="${MODEL_DEVICE:-auto}"

# Application paths
export PYTHONPATH="/app/src:${PYTHONPATH}"
export PYTHONUNBUFFERED=1
export PYTHONDONTWRITEBYTECODE=1

# =============================================================================
# Logging Functions
# =============================================================================

log() {
    echo "[$(date -Iseconds)] [ENTRYPOINT] $1" >&2
}

log_info() {
    log "INFO: $1"
}

log_error() {
    log "ERROR: $1"
}

log_warn() {
    log "WARN: $1"
}

# =============================================================================
# Signal Handling for Graceful Shutdown
# =============================================================================

# Process tracking
PID=""

# Graceful shutdown handler
shutdown_handler() {
    log_info "Received shutdown signal, initiating graceful shutdown..."
    
    if [ -n "$PID" ]; then
        log_info "Terminating main process (PID: $PID)"
        kill -TERM "$PID" 2>/dev/null || true
        
        # Wait for graceful shutdown
        local count=0
        while [ $count -lt 30 ] && kill -0 "$PID" 2>/dev/null; do
            sleep 1
            count=$((count + 1))
        done
        
        # Force kill if still running
        if kill -0 "$PID" 2>/dev/null; then
            log_warn "Process did not shutdown gracefully, forcing termination"
            kill -KILL "$PID" 2>/dev/null || true
        fi
    fi
    
    log_info "Shutdown complete"
    exit 0
}

# Trap signals for graceful shutdown
trap shutdown_handler SIGTERM SIGINT SIGQUIT

# =============================================================================
# Health Check Functions
# =============================================================================

check_python() {
    log_info "Checking Python environment..."
    python --version || {
        log_error "Python is not available"
        exit 1
    }
}

check_dependencies() {
    log_info "Checking critical dependencies..."
    
    # Check FastAPI
    python -c "import fastapi" || {
        log_error "FastAPI is not available"
        exit 1
    }
    
    # Check ONNX Runtime
    python -c "import onnxruntime" || {
        log_error "ONNX Runtime is not available"
        exit 1
    }
    
    # Check Redis (optional, warn only)
    python -c "import redis" || {
        log_warn "Redis client is not available, caching will be disabled"
    }
    
    log_info "Dependencies check completed"
}

check_device_availability() {
    log_info "Checking device availability..."
    
    python -c "
import sys
import logging
logging.basicConfig(level=logging.INFO)

try:
    from src.utils.device_detector import get_device_detector
    detector = get_device_detector()
    device_info = detector.get_device_info()
    
    print(f'Platform: {device_info[\"platform\"]}')
    print(f'Available providers: {device_info[\"available_providers\"]}')
    print(f'Best provider: {device_info[\"best_provider\"]}')
    
    if device_info['best_provider'] is None:
        print('WARNING: No execution providers available', file=sys.stderr)
        sys.exit(1)
        
except Exception as e:
    print(f'Device detection failed: {e}', file=sys.stderr)
    sys.exit(1)
" || {
        log_error "Device detection failed"
        exit 1
    }
}

check_write_permissions() {
    log_info "Checking write permissions..."
    
    # Check if we can write to logs directory
    if [ ! -w /app/logs ]; then
        log_warn "Cannot write to /app/logs directory"
    fi
    
    # Check if we can write to temp directory
    if [ ! -w /app/tmp ]; then
        log_warn "Cannot write to /app/tmp directory"
    fi
}

run_startup_checks() {
    log_info "Running startup checks..."
    check_python
    check_dependencies
    check_device_availability
    check_write_permissions
    log_info "Startup checks completed successfully"
}

# =============================================================================
# Redis Connection Check
# =============================================================================

check_redis_connection() {
    if [ "${REDIS_HOST:-}" != "" ]; then
        log_info "Checking Redis connection to ${REDIS_HOST}:${REDIS_PORT:-6379}..."
        
        python -c "
import redis
import os
import sys
import time

host = os.environ.get('REDIS_HOST', 'localhost')
port = int(os.environ.get('REDIS_PORT', 6379))
db = int(os.environ.get('REDIS_DB', 0))
password = os.environ.get('REDIS_PASSWORD')

try:
    client = redis.Redis(host=host, port=port, db=db, password=password, socket_timeout=5)
    client.ping()
    print(f'Redis connection successful to {host}:{port}')
except Exception as e:
    print(f'Redis connection failed: {e}', file=sys.stderr)
    print('Application will start without Redis caching', file=sys.stderr)
" || log_warn "Redis connection failed, continuing without caching"
    else
        log_info "No Redis configuration found, running without caching"
    fi
}

# =============================================================================
# Application Startup
# =============================================================================

determine_startup_mode() {
    # Determine the best startup command based on configuration
    local workers="${API_WORKERS:-0}"
    
    if [ "$workers" = "0" ] || [ "$workers" = "1" ]; then
        # Single worker mode - use uvicorn for better async performance
        log_info "Starting in single-worker mode with Uvicorn"
        echo "uvicorn"
    else
        # Multi-worker mode - use gunicorn
        log_info "Starting in multi-worker mode ($workers workers) with Gunicorn"
        echo "gunicorn"
    fi
}

start_application() {
    local mode
    mode=$(determine_startup_mode)
    
    if [ "$mode" = "uvicorn" ]; then
        log_info "Starting ONNX Inference API with Uvicorn..."
        exec python run.py --server uvicorn &
    else
        log_info "Starting ONNX Inference API with Gunicorn..."
        exec python run.py --server gunicorn --production &
    fi
    
    PID=$!
    log_info "Application started with PID: $PID"
}

# =============================================================================
# Main Execution
# =============================================================================

main() {
    log_info "=== ONNX Inference API Docker Container Starting ==="
    log_info "Container started at: $(date -Iseconds)"
    log_info "Running as user: $(id -un) ($(id -u))"
    log_info "Working directory: $(pwd)"
    
    # Print configuration
    log_info "Configuration:"
    log_info "  API_HOST: $API_HOST"
    log_info "  API_PORT: $API_PORT"
    log_info "  API_WORKERS: $API_WORKERS"
    log_info "  LOG_LEVEL: $LOG_LEVEL"
    log_info "  LOG_FORMAT: $LOG_FORMAT"
    log_info "  MODEL_DEVICE: $MODEL_DEVICE"
    
    # Run startup checks
    run_startup_checks
    
    # Check external dependencies
    check_redis_connection
    
    # Start the application
    start_application
    
    # Wait for the application to finish
    wait $PID
    
    log_info "Application process finished"
}

# =============================================================================
# Script Execution
# =============================================================================

# Handle special commands
case "${1:-}" in
    "bash"|"sh"|"/bin/bash"|"/bin/sh")
        log_info "Starting interactive shell"
        exec "$@"
        ;;
    "test")
        log_info "Running tests"
        exec python -m pytest test_api.py -v
        ;;
    "health-check")
        log_info "Running health check"
        python -c "
import urllib.request
try:
    response = urllib.request.urlopen('http://localhost:${API_PORT}/health', timeout=10)
    print('Health check passed')
    exit(0)
except Exception as e:
    print(f'Health check failed: {e}')
    exit(1)
"
        ;;
    "")
        # Default startup
        main
        ;;
    *)
        # Pass through other commands
        log_info "Executing command: $*"
        exec "$@"
        ;;
esac