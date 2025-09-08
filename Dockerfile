# =============================================================================
# ONNX Inference API - Enterprise-Grade Docker Configuration
# Multi-stage build with virtual environment isolation
# =============================================================================

# =============================================================================
# Stage 1: Builder - Build dependencies and create virtual environment
# =============================================================================
FROM python:3.11-slim as builder

# Set environment variables for build stage
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DEBIAN_FRONTEND=noninteractive

# Install system dependencies for building
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    g++ \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv

# Activate virtual environment
ENV PATH="/opt/venv/bin:$PATH"

# Upgrade pip and install build dependencies
RUN pip install --upgrade pip setuptools wheel

# Copy requirements files
COPY requirements.txt requirements-gpu.txt ./

# Install Python dependencies in virtual environment
RUN pip install --no-deps -r requirements.txt

# =============================================================================
# Stage 2: Runtime - Minimal production image
# =============================================================================
FROM python:3.11-slim as runtime

# Set environment variables for production
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH="/app/src" \
    # Application settings
    API_HOST=0.0.0.0 \
    API_PORT=8000 \
    API_WORKERS=0 \
    # Model configuration
    MODEL_PATH=/app/models/model.onnx \
    MODEL_DEVICE=auto \
    # Production settings
    LOG_LEVEL=INFO \
    LOG_FORMAT=json

# Install only runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd -r onnx && useradd -r -g onnx -s /bin/bash -d /app onnx

# Create application directories
RUN mkdir -p /app/src /app/models /app/logs /app/tmp && \
    chown -R onnx:onnx /app

# Copy virtual environment from builder stage
COPY --from=builder --chown=onnx:onnx /opt/venv /opt/venv

# Set working directory
WORKDIR /app

# Copy application code
COPY --chown=onnx:onnx src/ ./src/
COPY --chown=onnx:onnx run.py test_api.py ./
COPY --chown=onnx:onnx .env.example ./.env.example

# Copy entrypoint script
COPY --chown=onnx:onnx docker/entrypoint.sh ./entrypoint.sh
RUN chmod +x ./entrypoint.sh

# Switch to non-root user
USER onnx

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Set entrypoint
ENTRYPOINT ["./entrypoint.sh"]

# Default command
CMD ["python", "run.py", "--production"]

# =============================================================================
# Build labels for metadata
# =============================================================================
LABEL maintainer="ONNX Inference API Team" \
      version="1.0.0" \
      description="Enterprise-grade ONNX Inference API with FastAPI" \
      org.opencontainers.image.title="ONNX Inference API" \
      org.opencontainers.image.description="OpenAI-compatible ONNX inference API" \
      org.opencontainers.image.version="1.0.0" \
      org.opencontainers.image.vendor="ONNX Inference Team"