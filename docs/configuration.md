# Configuration Guide

Panduan lengkap konfigurasi ONNX Inference API menggunakan environment variables dan file `.env`.

## Overview

ONNX Inference API menggunakan [Pydantic Settings](https://docs.pydantic.dev/latest/usage/pydantic_settings/) untuk manajemen konfigurasi. Semua parameter dapat dikonfigurasi melalui:

1. **Environment Variables** - Prioritas tertinggi
2. **`.env` File** - File konfigurasi lokal
3. **Default Values** - Nilai default jika tidak dikonfigurasi

## File Konfigurasi

### .env File

Buat file `.env` di root directory proyek:

```bash
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4
API_RELOAD=false

# Model Configuration  
MODEL_PATH=/models/model.onnx
MODEL_DEVICE=auto
MODEL_PROVIDERS=CPUExecutionProvider,CUDAExecutionProvider,CoreMLExecutionProvider
MODEL_CACHE_SIZE=128
MODEL_MAX_BATCH_SIZE=32
MODEL_TIMEOUT=30

# OpenAI API Compatibility
DEFAULT_MODEL_NAME=onnx-model
MAX_TOKENS=4096
DEFAULT_TEMPERATURE=0.7
DEFAULT_TOP_P=1.0

# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=
REDIS_SSL=false
REDIS_TIMEOUT=5.0
REDIS_CACHE_TTL=3600
REDIS_MAX_CONNECTIONS=10

# Rate Limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS_PER_MINUTE=60
RATE_LIMIT_REQUESTS_PER_HOUR=1000
RATE_LIMIT_REQUESTS_PER_DAY=10000
RATE_LIMIT_BURST_SIZE=10

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
LOG_FILE=

# Security & CORS
CORS_ENABLED=true
CORS_ORIGINS=*
TRUSTED_IPS=127.0.0.1,::1

# Performance
ASYNC_POOL_SIZE=100
MAX_CONCURRENT_REQUESTS=50
REQUEST_TIMEOUT=60
KEEPALIVE_TIMEOUT=5

# Health Checks
HEALTH_CHECK_ENDPOINT=/health
HEALTH_CHECK_ENABLED=true
READY_CHECK_ENDPOINT=/ready

# Development
PROFILE_ENABLED=false
```

---

## Configuration Sections

### 1. API Configuration

Konfigurasi server HTTP dan deployment.

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `API_HOST` | string | `"0.0.0.0"` | Host address untuk bind server |
| `API_PORT` | integer | `8000` | Port number untuk HTTP server |
| `API_WORKERS` | integer | `4` | Jumlah worker processes untuk Gunicorn |
| `API_RELOAD` | boolean | `false` | Enable auto-reload untuk development |

#### Examples

```bash
# Production - bind ke semua interfaces
API_HOST=0.0.0.0
API_PORT=8000

# Development - localhost only  
API_HOST=127.0.0.1
API_PORT=8000

# Custom port
API_PORT=8080

# Auto-reload untuk development
API_RELOAD=true

# Multi-worker production
API_WORKERS=8
```

---

### 2. Model Configuration

Konfigurasi ONNX model dan inference engine.

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `MODEL_PATH` | string | `"/models/model.onnx"` | Path ke file ONNX model |
| `MODEL_DEVICE` | string | `"auto"` | Device target: `auto`, `cpu`, `cuda`, `coreml` |
| `MODEL_PROVIDERS` | string | `"CPUExecutionProvider,CUDAExecutionProvider,CoreMLExecutionProvider"` | ONNX execution providers (comma-separated) |
| `MODEL_CACHE_SIZE` | integer | `128` | Model cache size dalam MB |
| `MODEL_MAX_BATCH_SIZE` | integer | `32` | Maximum batch size untuk inference |
| `MODEL_TIMEOUT` | integer | `30` | Timeout untuk model loading dalam detik |

#### Device Configuration

**Auto Detection (Recommended)**
```bash
MODEL_DEVICE=auto
MODEL_PROVIDERS=CPUExecutionProvider,CUDAExecutionProvider,CoreMLExecutionProvider
```

**Specific Device Targeting**
```bash
# CPU only
MODEL_DEVICE=cpu
MODEL_PROVIDERS=CPUExecutionProvider

# NVIDIA GPU
MODEL_DEVICE=cuda
MODEL_PROVIDERS=CUDAExecutionProvider,CPUExecutionProvider

# Apple Silicon (M1/M2/M3)
MODEL_DEVICE=coreml
MODEL_PROVIDERS=CoreMLExecutionProvider,CPUExecutionProvider
```

#### Model Path Examples

```bash
# Absolute path
MODEL_PATH=/opt/models/llama-7b.onnx

# Relative path
MODEL_PATH=./models/my-model.onnx

# Environment-specific
MODEL_PATH=${HOME}/ml-models/production.onnx
```

#### Performance Tuning

```bash
# Large model - increase cache
MODEL_CACHE_SIZE=512
MODEL_MAX_BATCH_SIZE=8

# Small model - optimize for throughput  
MODEL_CACHE_SIZE=64
MODEL_MAX_BATCH_SIZE=64

# Production timeout
MODEL_TIMEOUT=60
```

---

### 3. OpenAI API Compatibility

Parameter default untuk kompatibilitas OpenAI API.

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `DEFAULT_MODEL_NAME` | string | `"onnx-model"` | Nama model default untuk responses |
| `MAX_TOKENS` | integer | `4096` | Maximum tokens per completion |
| `DEFAULT_TEMPERATURE` | float | `0.7` | Default temperature untuk sampling |
| `DEFAULT_TOP_P` | float | `1.0` | Default top-p untuk nucleus sampling |

#### Examples

```bash
# Conservative defaults untuk factual responses
DEFAULT_TEMPERATURE=0.1
DEFAULT_TOP_P=0.5
MAX_TOKENS=512

# Creative defaults untuk content generation
DEFAULT_TEMPERATURE=1.0
DEFAULT_TOP_P=0.95
MAX_TOKENS=2048

# Custom model naming
DEFAULT_MODEL_NAME=my-llm-v1.0
```

---

### 4. Redis Configuration

Konfigurasi Redis cache untuk performance optimization.

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `REDIS_HOST` | string | `"localhost"` | Redis server hostname |
| `REDIS_PORT` | integer | `6379` | Redis server port |
| `REDIS_DB` | integer | `0` | Redis database number |
| `REDIS_PASSWORD` | string | `null` | Redis password (optional) |
| `REDIS_SSL` | boolean | `false` | Enable SSL connection |
| `REDIS_TIMEOUT` | float | `5.0` | Connection timeout dalam detik |
| `REDIS_CACHE_TTL` | integer | `3600` | Cache TTL dalam detik (1 hour) |
| `REDIS_MAX_CONNECTIONS` | integer | `10` | Maximum connection pool size |

#### Local Development

```bash
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=
REDIS_SSL=false
```

#### Production Redis

```bash
REDIS_HOST=redis.production.com
REDIS_PORT=6380
REDIS_DB=1
REDIS_PASSWORD=secure-password
REDIS_SSL=true
REDIS_TIMEOUT=10.0
REDIS_MAX_CONNECTIONS=20
```

#### Redis Cluster

```bash
REDIS_HOST=redis-cluster.internal
REDIS_PORT=6379
REDIS_PASSWORD=cluster-auth-token
REDIS_SSL=true
```

#### Cache Optimization

```bash
# Short TTL untuk development
REDIS_CACHE_TTL=300    # 5 minutes

# Long TTL untuk stable models  
REDIS_CACHE_TTL=86400  # 24 hours

# Disable cache
REDIS_CACHE_TTL=0

# High-traffic optimization
REDIS_MAX_CONNECTIONS=50
REDIS_TIMEOUT=1.0
```

---

### 5. Rate Limiting

Pembatasan request berdasarkan IP address.

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `RATE_LIMIT_ENABLED` | boolean | `true` | Enable/disable rate limiting |
| `RATE_LIMIT_REQUESTS_PER_MINUTE` | integer | `60` | Requests per minute per IP |
| `RATE_LIMIT_REQUESTS_PER_HOUR` | integer | `1000` | Requests per hour per IP |
| `RATE_LIMIT_REQUESTS_PER_DAY` | integer | `10000` | Requests per day per IP |
| `RATE_LIMIT_BURST_SIZE` | integer | `10` | Burst requests allowed |

#### Development - Relaxed Limits

```bash
RATE_LIMIT_ENABLED=false
# atau
RATE_LIMIT_REQUESTS_PER_MINUTE=1000
RATE_LIMIT_REQUESTS_PER_HOUR=50000
RATE_LIMIT_REQUESTS_PER_DAY=500000
```

#### Production - Conservative Limits

```bash
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS_PER_MINUTE=30
RATE_LIMIT_REQUESTS_PER_HOUR=500
RATE_LIMIT_REQUESTS_PER_DAY=5000
RATE_LIMIT_BURST_SIZE=5
```

#### High-Traffic Production

```bash
RATE_LIMIT_REQUESTS_PER_MINUTE=200
RATE_LIMIT_REQUESTS_PER_HOUR=10000
RATE_LIMIT_REQUESTS_PER_DAY=100000
RATE_LIMIT_BURST_SIZE=20
```

---

### 6. Logging Configuration

Konfigurasi logging dan observability.

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `LOG_LEVEL` | string | `"INFO"` | Log level: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `LOG_FORMAT` | string | `"json"` | Log format: `json` atau `text` |
| `LOG_FILE` | string | `null` | Path ke log file (optional) |

#### Development Logging

```bash
LOG_LEVEL=DEBUG
LOG_FORMAT=text
LOG_FILE=
```

#### Production Logging

```bash
LOG_LEVEL=INFO
LOG_FORMAT=json
LOG_FILE=/var/log/onnx-inference/app.log
```

#### Log Levels

- **`DEBUG`**: Detailed diagnostic information
- **`INFO`**: General information about application operation
- **`WARNING`**: Warning messages untuk potential issues
- **`ERROR`**: Error messages untuk handled exceptions
- **`CRITICAL`**: Critical errors yang menyebabkan application failure

#### Log Format Examples

**JSON Format (Production)**
```json
{"timestamp": "2024-01-15T10:30:00Z", "level": "INFO", "message": "Request processed", "duration": 0.125, "endpoint": "/chat/completions"}
```

**Text Format (Development)**
```
2024-01-15 10:30:00 - INFO - Request processed in 0.125s - /chat/completions
```

---

### 7. Security & CORS

Konfigurasi keamanan dan cross-origin requests.

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `CORS_ENABLED` | boolean | `true` | Enable CORS middleware |
| `CORS_ORIGINS` | string | `"*"` | Allowed origins (comma-separated) |
| `TRUSTED_IPS` | string | `"127.0.0.1,::1"` | Trusted IP addresses |

#### Development CORS

```bash
CORS_ENABLED=true
CORS_ORIGINS=*
TRUSTED_IPS=127.0.0.1,::1,192.168.1.100
```

#### Production CORS

```bash
CORS_ENABLED=true
CORS_ORIGINS=https://myapp.com,https://api.myapp.com
TRUSTED_IPS=10.0.0.0/8,172.16.0.0/12,192.168.0.0/16
```

#### Disable CORS

```bash
CORS_ENABLED=false
```

---

### 8. Performance Tuning

Konfigurasi performa dan concurrency.

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `ASYNC_POOL_SIZE` | integer | `100` | Async task pool size |
| `MAX_CONCURRENT_REQUESTS` | integer | `50` | Maximum concurrent requests |
| `REQUEST_TIMEOUT` | integer | `60` | Request timeout dalam detik |
| `KEEPALIVE_TIMEOUT` | integer | `5` | HTTP keepalive timeout |

#### High-Performance Setup

```bash
ASYNC_POOL_SIZE=200
MAX_CONCURRENT_REQUESTS=100
REQUEST_TIMEOUT=30
KEEPALIVE_TIMEOUT=2
```

#### Resource-Constrained Setup

```bash
ASYNC_POOL_SIZE=50
MAX_CONCURRENT_REQUESTS=20
REQUEST_TIMEOUT=120
KEEPALIVE_TIMEOUT=10
```

---

### 9. Health Checks

Konfigurasi monitoring dan health checks.

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `HEALTH_CHECK_ENDPOINT` | string | `"/health"` | Health check endpoint path |
| `HEALTH_CHECK_ENABLED` | boolean | `true` | Enable health check endpoint |
| `READY_CHECK_ENDPOINT` | string | `"/ready"` | Readiness check endpoint path |

#### Custom Health Check Paths

```bash
HEALTH_CHECK_ENDPOINT=/api/health
READY_CHECK_ENDPOINT=/api/ready
```

#### Disable Health Checks

```bash
HEALTH_CHECK_ENABLED=false
```

---

### 10. Development Settings

Konfigurasi khusus development dan debugging.

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `PROFILE_ENABLED` | boolean | `false` | Enable performance profiling |

#### Development Mode

```bash
PROFILE_ENABLED=true
LOG_LEVEL=DEBUG
API_RELOAD=true
```

---

## Environment-Specific Configurations

### Development Environment

```bash
# .env.development
API_HOST=127.0.0.1
API_PORT=8000
API_RELOAD=true

MODEL_PATH=./models/dev-model.onnx
MODEL_DEVICE=cpu

REDIS_HOST=localhost
REDIS_CACHE_TTL=300

RATE_LIMIT_ENABLED=false

LOG_LEVEL=DEBUG
LOG_FORMAT=text

PROFILE_ENABLED=true
```

### Staging Environment

```bash
# .env.staging
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=2

MODEL_PATH=/opt/models/staging-model.onnx
MODEL_DEVICE=auto

REDIS_HOST=redis-staging.internal
REDIS_PASSWORD=staging-password
REDIS_CACHE_TTL=1800

RATE_LIMIT_REQUESTS_PER_MINUTE=120

LOG_LEVEL=INFO
LOG_FORMAT=json
LOG_FILE=/var/log/onnx-inference/staging.log
```

### Production Environment

```bash
# .env.production
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=8

MODEL_PATH=/opt/models/production-model.onnx
MODEL_DEVICE=cuda
MODEL_CACHE_SIZE=512

REDIS_HOST=redis-production.internal
REDIS_PASSWORD=${REDIS_PRODUCTION_PASSWORD}
REDIS_SSL=true
REDIS_CACHE_TTL=3600
REDIS_MAX_CONNECTIONS=20

RATE_LIMIT_REQUESTS_PER_MINUTE=60
RATE_LIMIT_REQUESTS_PER_HOUR=1000
RATE_LIMIT_REQUESTS_PER_DAY=10000

LOG_LEVEL=INFO
LOG_FORMAT=json
LOG_FILE=/var/log/onnx-inference/production.log

CORS_ORIGINS=https://myapp.com,https://admin.myapp.com

MAX_CONCURRENT_REQUESTS=100
REQUEST_TIMEOUT=30
```

---

## Docker Configuration

### Docker Environment Variables

```dockerfile
# Dockerfile
ENV API_HOST=0.0.0.0
ENV API_PORT=8000
ENV MODEL_PATH=/app/models/model.onnx
ENV REDIS_HOST=redis
ENV LOG_LEVEL=INFO
```

### Docker Compose

```yaml
# docker-compose.yml
version: '3.8'
services:
  onnx-api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - API_HOST=0.0.0.0
      - API_PORT=8000
      - MODEL_PATH=/app/models/model.onnx
      - REDIS_HOST=redis
      - REDIS_PORT=6379
    volumes:
      - ./models:/app/models
    depends_on:
      - redis
      
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
```

---

## Kubernetes Configuration

### ConfigMap

```yaml
# config.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: onnx-inference-config
data:
  API_HOST: "0.0.0.0"
  API_PORT: "8000"
  MODEL_DEVICE: "auto"
  REDIS_HOST: "redis-service"
  REDIS_PORT: "6379"
  LOG_LEVEL: "INFO"
  LOG_FORMAT: "json"
  RATE_LIMIT_ENABLED: "true"
```

### Secret

```yaml
# secrets.yaml
apiVersion: v1
kind: Secret
metadata:
  name: onnx-inference-secrets
type: Opaque
stringData:
  REDIS_PASSWORD: "secure-redis-password"
```

### Deployment

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: onnx-inference-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: onnx-inference-api
  template:
    metadata:
      labels:
        app: onnx-inference-api
    spec:
      containers:
      - name: api
        image: onnx-inference-api:latest
        ports:
        - containerPort: 8000
        envFrom:
        - configMapRef:
            name: onnx-inference-config
        - secretRef:
            name: onnx-inference-secrets
        volumeMounts:
        - name: model-storage
          mountPath: /app/models
      volumes:
      - name: model-storage
        persistentVolumeClaim:
          claimName: model-pvc
```

---

## Configuration Validation

API melakukan validasi konfigurasi saat startup dan akan menampilkan error jika ada parameter yang tidak valid.

### Common Validation Errors

```bash
# Invalid port
API_PORT=abc
# Error: field required (type=value_error.missing)

# Invalid log level  
LOG_LEVEL=INVALID
# Error: unexpected value; permitted: 'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'

# Invalid temperature
DEFAULT_TEMPERATURE=-1.0
# Error: ensure this value is greater than or equal to 0.0
```

### Configuration Testing

Test konfigurasi tanpa menjalankan server:

```bash
python -c "from src.core.config import settings; print('Configuration valid:', settings.dict())"
```

---

## Environment Variable Priority

1. **System Environment Variables** (highest priority)
2. **`.env` file** 
3. **Default values** (lowest priority)

### Override Examples

```bash
# .env file
API_PORT=8000

# Override dengan environment variable
export API_PORT=9000
python run.py  # Will use port 9000

# Override untuk single run
API_PORT=8080 python run.py  # Will use port 8080
```

---

## Best Practices

### Security

1. **Jangan commit file `.env` ke repository**
2. **Gunakan secrets management untuk production**
3. **Batasi CORS origins untuk production**
4. **Enable rate limiting untuk public APIs**

### Performance

1. **Tune `MAX_CONCURRENT_REQUESTS` berdasarkan hardware**
2. **Adjust `MODEL_CACHE_SIZE` berdasarkan available memory**
3. **Gunakan Redis untuk high-traffic environments**
4. **Monitor dan adjust rate limits berdasarkan usage patterns**

### Monitoring

1. **Enable structured logging (JSON) untuk production**
2. **Gunakan separate log files untuk audit trail**
3. **Monitor health check endpoints**
4. **Set reasonable timeouts untuk external dependencies**

### Development

1. **Gunakan `.env.development` untuk local development**
2. **Enable debug logging dan profiling**
3. **Disable rate limiting untuk testing**
4. **Gunakan auto-reload untuk faster development**

---

Untuk troubleshooting konfigurasi, lihat [troubleshooting guide](./troubleshooting.md).