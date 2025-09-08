# Installation & Deployment Guide

Panduan lengkap instalasi dan deployment ONNX Inference API untuk berbagai environment.

## System Requirements

### Minimum Requirements
- **Python**: 3.8 atau yang lebih baru
- **Memory**: 4GB RAM minimum, 8GB recommended
- **Storage**: 2GB free space untuk dependencies dan models
- **Network**: Internet access untuk download dependencies

### Recommended Requirements
- **Python**: 3.10 atau 3.11 (optimal performance)
- **Memory**: 16GB+ RAM untuk large models
- **Storage**: 20GB+ SSD untuk models dan cache
- **GPU**: NVIDIA GPU dengan CUDA 11.8+ untuk GPU acceleration
- **Redis**: Dedicated Redis instance untuk production

### Supported Platforms
- **Linux**: Ubuntu 18.04+, CentOS 7+, RHEL 8+
- **macOS**: 10.15+ (Intel), 11.0+ (Apple Silicon M1/M2/M3)
- **Windows**: Windows 10+, Windows Server 2019+

---

## Quick Installation

### 1. Clone Repository

```bash
git clone <repository-url>
cd onnx-inference
```

### 2. Create Virtual Environment

```bash
# Linux/macOS
python -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
# CPU-only installation
pip install -r requirements.txt

# GPU-enabled installation (NVIDIA CUDA)
pip install -r requirements-gpu.txt
```

### 4. Configure Environment

```bash
# Copy example configuration
cp .env.example .env

# Edit configuration
nano .env  # atau editor lain
```

### 5. Start Development Server

```bash
python run.py --dev
```

Server akan berjalan di `http://localhost:8000`

---

## Detailed Installation

### Python Environment Setup

#### Using pyenv (Recommended)

```bash
# Install pyenv (Linux)
curl https://pyenv.run | bash

# Install pyenv (macOS)
brew install pyenv

# Install Python 3.11
pyenv install 3.11.7
pyenv local 3.11.7

# Verify version
python --version  # Should show Python 3.11.7
```

#### Using Conda

```bash
# Create conda environment
conda create -n onnx-inference python=3.11
conda activate onnx-inference

# Navigate to project
cd onnx-inference
```

### Dependencies Installation

#### CPU-Only Setup (Default)

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

Dependencies include:
- `fastapi==0.116.1` - Web framework
- `uvicorn[standard]==0.35.0` - ASGI server
- `onnxruntime>=1.20.0` - ONNX Runtime (CPU)
- `redis[hiredis]==5.1.1` - Redis client
- `pydantic==2.10.3` - Data validation

#### GPU Setup (NVIDIA CUDA)

```bash
pip install --upgrade pip
pip install -r requirements-gpu.txt
```

Additional GPU dependencies:
- `onnxruntime-gpu>=1.20.0` - ONNX Runtime with CUDA support
- CUDA toolkit dependencies

#### Development Setup

```bash
pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt  # If available

# Install in development mode
pip install -e .
```

---

## Model Setup

### 1. Prepare ONNX Model

Pastikan Anda memiliki model ONNX yang valid:

```bash
# Create models directory
mkdir -p models

# Copy your model
cp /path/to/your/model.onnx models/

# Or download example model
wget -O models/example-model.onnx https://example.com/model.onnx
```

### 2. Configure Model Path

Edit file `.env`:

```bash
MODEL_PATH=./models/your-model.onnx
MODEL_DEVICE=auto
```

### 3. Verify Model Loading

```bash
python -c "
from src.core.inference_engine import inference_engine
import asyncio
asyncio.run(inference_engine.initialize())
print('Model loaded successfully!')
"
```

---

## Redis Setup

### Local Redis (Development)

#### Linux (Ubuntu/Debian)

```bash
# Install Redis
sudo apt update
sudo apt install redis-server

# Start Redis
sudo systemctl start redis-server
sudo systemctl enable redis-server

# Test connection
redis-cli ping  # Should return PONG
```

#### macOS

```bash
# Install Redis with Homebrew
brew install redis

# Start Redis
brew services start redis

# Test connection
redis-cli ping  # Should return PONG
```

#### Docker Redis

```bash
# Run Redis container
docker run -d \
  --name redis \
  -p 6379:6379 \
  redis:7-alpine

# Test connection
docker exec redis redis-cli ping
```

### Redis Configuration

Edit `.env` file:

```bash
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=  # Leave empty for local development
```

---

## Configuration

### Basic Configuration

Create `.env` file dengan konfigurasi minimal:

```bash
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Model Configuration
MODEL_PATH=./models/your-model.onnx
MODEL_DEVICE=auto

# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379

# Logging
LOG_LEVEL=INFO
```

### Development Configuration

```bash
# API Configuration
API_HOST=127.0.0.1
API_PORT=8000
API_RELOAD=true

# Model Configuration
MODEL_PATH=./models/dev-model.onnx
MODEL_DEVICE=cpu

# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379

# Rate Limiting
RATE_LIMIT_ENABLED=false

# Logging
LOG_LEVEL=DEBUG
LOG_FORMAT=text

# Development features
PROFILE_ENABLED=true
```

### Production Configuration

```bash
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4

# Model Configuration
MODEL_PATH=/opt/models/production-model.onnx
MODEL_DEVICE=cuda
MODEL_CACHE_SIZE=512

# Redis Configuration
REDIS_HOST=redis.internal
REDIS_PORT=6379
REDIS_PASSWORD=secure-password
REDIS_SSL=true

# Rate Limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS_PER_MINUTE=60

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
LOG_FILE=/var/log/onnx-inference/app.log

# Security
CORS_ORIGINS=https://myapp.com,https://api.myapp.com
TRUSTED_IPS=10.0.0.0/8,172.16.0.0/12,192.168.0.0/16
```

---

## Running the Server

### Development Mode

```bash
# Basic development server
python run.py --dev

# Custom port
API_PORT=8080 python run.py --dev

# Debug mode
LOG_LEVEL=DEBUG python run.py --dev
```

### Production Mode

#### Single Worker (Uvicorn)

```bash
python run.py --server uvicorn
```

#### Multi-Worker (Gunicorn)

```bash
# Default workers (auto-calculated)
python run.py --server gunicorn --production

# Custom worker count
API_WORKERS=8 python run.py --server gunicorn --production
```

#### Background Process

```bash
# Using nohup
nohup python run.py --production > logs/app.log 2>&1 &

# Using screen
screen -S onnx-api
python run.py --production
# Press Ctrl+A, then D to detach

# Using tmux
tmux new-session -d -s onnx-api 'python run.py --production'
```

---

## Docker Deployment

### Enterprise Docker Setup

Proyek ini dilengkapi dengan Docker configurations enterprise-grade menggunakan multi-stage builds dan best practices keamanan.

#### Available Docker Images

- **`onnx-inference:latest`** - CPU version dengan optimasi production
- **`onnx-inference:gpu-latest`** - NVIDIA GPU version dengan CUDA support
- **`onnx-inference:prod`** - Production-optimized image

#### Docker Build Commands

```bash
# CPU Version (Default)
docker build -t onnx-inference:cpu .

# GPU Version with CUDA
docker build -f Dockerfile.gpu -t onnx-inference:gpu .

# Production Build dengan cache optimization
docker build \
  --build-arg BUILDKIT_INLINE_CACHE=1 \
  --cache-from onnx-inference:latest \
  -t onnx-inference:prod .
```

#### Docker Compose Environments

**Development Environment:**
```bash
# Start development environment
docker-compose up -d

# View logs
docker-compose logs -f onnx-api

# Stop services
docker-compose down
```

**Production Environment:**
```bash
# Production deployment
docker-compose -f docker-compose.prod.yml up -d

# Scale API instances
docker-compose -f docker-compose.prod.yml up -d --scale onnx-api=3

# Production logs
docker-compose -f docker-compose.prod.yml logs -f
```

**GPU Environment:**
```bash
# GPU-enabled deployment
docker-compose -f docker-compose.gpu.yml up -d

# Verify GPU access
docker exec -it onnx-inference-api-gpu nvidia-smi
```

#### Docker Features

- **Multi-stage builds** untuk optimasi image size dan keamanan
- **Non-root user execution** untuk enhanced security
- **Virtual environment isolation** dalam container
- **Health checks** dan graceful shutdown handling
- **Resource limits** dan memory optimization
- **Production-ready logging** dengan structured JSON output
- **Security hardening** dengan read-only root filesystem

#### Quick Docker Commands

```bash
# Build dan run single container
docker build -t onnx-inference .
docker run -d \
  --name onnx-api \
  -p 8000:8000 \
  -v $(pwd)/models:/app/models \
  -e MODEL_PATH=/app/models/your-model.onnx \
  onnx-inference

# Check container health
docker exec onnx-api curl -f http://localhost:8000/health

# View detailed logs
docker logs --tail=100 -f onnx-api
```

Untuk panduan Docker deployment lengkap, lihat [DOCKER_README.md](../DOCKER_README.md).

---

### Kubernetes Deployment

Project ini menyediakan complete Kubernetes manifests untuk production deployment dengan enterprise-grade features.

#### Kubernetes Features

- **Complete manifest suite** - 8 YAML files untuk full orchestration
- **RBAC configuration** - Role-based access control dengan minimal permissions
- **Secrets management** - Secure handling untuk Redis passwords dan TLS certificates
- **Horizontal Pod Autoscaler** - Auto-scaling berdasarkan CPU/memory metrics
- **Ingress dengan SSL** - TLS termination dengan cert-manager integration
- **Service monitoring** - Health checks dan readiness probes
- **Resource management** - CPU/memory requests dan limits
- **Security hardening** - Non-root execution dan network policies

#### Quick Kubernetes Deployment

```bash
# Create namespace dan basic resources
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/secrets.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/rbac.yaml

# Deploy storage dan services
kubectl apply -f k8s/pvc.yaml
kubectl apply -f k8s/service.yaml

# Deploy applications
kubectl apply -f k8s/deployment.yaml

# Setup autoscaling
kubectl apply -f k8s/hpa.yaml

# Configure ingress (optional)
kubectl apply -f k8s/ingress.yaml
```

#### Scaling dan Management

```bash
# Check deployment status
kubectl get all -n onnx-inference

# View pods dan logs
kubectl get pods -n onnx-inference
kubectl logs -f deployment/onnx-inference-api -n onnx-inference

# Manual scaling
kubectl scale deployment onnx-inference-api --replicas=5 -n onnx-inference

# Rolling update
kubectl set image deployment/onnx-inference-api \
  onnx-inference-api=onnx-inference:v2.0.0 -n onnx-inference

# Check rollout status
kubectl rollout status deployment/onnx-inference-api -n onnx-inference
```

#### Production Considerations

- **Resource Limits**: CPU/memory limits sudah dikonfigurasi untuk optimal performance
- **Health Checks**: Liveness dan readiness probes untuk service reliability
- **Security**: RBAC dengan minimal permissions, non-root containers
- **High Availability**: Multi-replica deployment dengan anti-affinity rules
- **Monitoring**: Prometheus-ready dengan metrics endpoints
- **Logging**: Structured JSON logging untuk centralized log aggregation

Untuk panduan Kubernetes deployment lengkap dan troubleshooting, lihat [DOCKER_README.md](../DOCKER_README.md#kubernetes-deployment).

---

## Advanced Kubernetes Deployment

### Namespace

```yaml
# namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: onnx-inference
```

### ConfigMap

```yaml
# configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: onnx-inference-config
  namespace: onnx-inference
data:
  API_HOST: "0.0.0.0"
  API_PORT: "8000"
  MODEL_DEVICE: "auto"
  REDIS_HOST: "redis-service"
  LOG_LEVEL: "INFO"
  LOG_FORMAT: "json"
```

### Secret

```yaml
# secret.yaml
apiVersion: v1
kind: Secret
metadata:
  name: onnx-inference-secrets
  namespace: onnx-inference
type: Opaque
stringData:
  REDIS_PASSWORD: "secure-redis-password"
```

### PersistentVolumeClaim

```yaml
# pvc.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: model-pvc
  namespace: onnx-inference
spec:
  accessModes:
    - ReadOnlyMany
  resources:
    requests:
      storage: 10Gi
  storageClassName: fast-ssd
```

### Deployment

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: onnx-inference-api
  namespace: onnx-inference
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
          readOnly: true
        resources:
          requests:
            cpu: 500m
            memory: 1Gi
          limits:
            cpu: 2000m
            memory: 4Gi
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
      volumes:
      - name: model-storage
        persistentVolumeClaim:
          claimName: model-pvc
```

### Service

```yaml
# service.yaml
apiVersion: v1
kind: Service
metadata:
  name: onnx-inference-service
  namespace: onnx-inference
spec:
  selector:
    app: onnx-inference-api
  ports:
  - name: http
    port: 80
    targetPort: 8000
  type: ClusterIP
```

### Ingress

```yaml
# ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: onnx-inference-ingress
  namespace: onnx-inference
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
spec:
  tls:
  - hosts:
    - api.mycompany.com
    secretName: onnx-inference-tls
  rules:
  - host: api.mycompany.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: onnx-inference-service
            port:
              number: 80
```

### Redis Deployment

```yaml
# redis-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: redis
  namespace: onnx-inference
spec:
  replicas: 1
  selector:
    matchLabels:
      app: redis
  template:
    metadata:
      labels:
        app: redis
    spec:
      containers:
      - name: redis
        image: redis:7-alpine
        ports:
        - containerPort: 6379
        volumeMounts:
        - name: redis-data
          mountPath: /data
      volumes:
      - name: redis-data
        emptyDir: {}

---
apiVersion: v1
kind: Service
metadata:
  name: redis-service
  namespace: onnx-inference
spec:
  selector:
    app: redis
  ports:
  - port: 6379
    targetPort: 6379
```

### Deploy to Kubernetes

```bash
# Apply all manifests
kubectl apply -f namespace.yaml
kubectl apply -f configmap.yaml
kubectl apply -f secret.yaml
kubectl apply -f pvc.yaml
kubectl apply -f redis-deployment.yaml
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
kubectl apply -f ingress.yaml

# Check deployment status
kubectl get all -n onnx-inference

# View logs
kubectl logs -f deployment/onnx-inference-api -n onnx-inference

# Scale deployment
kubectl scale deployment onnx-inference-api --replicas=5 -n onnx-inference
```

---

## Production Considerations

### Performance Tuning

#### Hardware Optimization

```bash
# CPU-optimized
MODEL_DEVICE=cpu
API_WORKERS=8  # Match CPU cores
MODEL_MAX_BATCH_SIZE=32

# GPU-optimized
MODEL_DEVICE=cuda
API_WORKERS=4  # Fewer workers with GPU
MODEL_CACHE_SIZE=512
```

#### Connection Pooling

```bash
# High-traffic settings
MAX_CONCURRENT_REQUESTS=100
ASYNC_POOL_SIZE=200
REDIS_MAX_CONNECTIONS=20
```

### Security

#### Network Security

```bash
# Production security
API_HOST=0.0.0.0  # Bind to all interfaces
CORS_ORIGINS=https://myapp.com,https://admin.myapp.com
TRUSTED_IPS=10.0.0.0/8,172.16.0.0/12,192.168.0.0/16
```

#### TLS/SSL

```bash
# Environment variables for SSL
SSL_KEYFILE=/etc/ssl/private/api.key
SSL_CERTFILE=/etc/ssl/certs/api.crt

# Run with SSL
python run.py --production
```

### Monitoring & Logging

#### Structured Logging

```bash
LOG_LEVEL=INFO
LOG_FORMAT=json
LOG_FILE=/var/log/onnx-inference/app.log
```

#### Health Checks

```bash
# Configure health check endpoints
HEALTH_CHECK_ENABLED=true
HEALTH_CHECK_ENDPOINT=/health
READY_CHECK_ENDPOINT=/ready
```

### Backup & Recovery

#### Model Backup

```bash
# Backup models directory
tar -czf models-backup-$(date +%Y%m%d).tar.gz models/

# Sync to remote storage
rsync -av models/ backup-server:/backups/onnx-models/
```

#### Configuration Backup

```bash
# Backup configuration
cp .env .env.backup-$(date +%Y%m%d)

# Version control
git add .env.example
git commit -m "Update configuration template"
```

---

## Troubleshooting

### Common Installation Issues

#### Python Version Conflicts

```bash
# Check Python version
python --version

# Use specific Python version
python3.11 -m venv venv
```

#### Missing System Dependencies

```bash
# Linux - install build tools
sudo apt-get install build-essential python3-dev

# macOS - install Xcode tools
xcode-select --install
```

#### ONNX Runtime Issues

```bash
# Verify ONNX Runtime installation
python -c "import onnxruntime; print(onnxruntime.__version__)"

# Check available providers
python -c "import onnxruntime; print(onnxruntime.get_available_providers())"
```

#### Redis Connection Issues

```bash
# Test Redis connection
redis-cli ping

# Check Redis configuration
redis-cli config get "*"

# Verify Redis is running
sudo systemctl status redis
```

### Performance Issues

#### Memory Usage

```bash
# Monitor memory usage
top -p $(pgrep -f "python run.py")

# Adjust model cache
MODEL_CACHE_SIZE=256  # Reduce if memory limited
```

#### Request Timeouts

```bash
# Increase timeouts
REQUEST_TIMEOUT=120
MODEL_TIMEOUT=60
```

### Service Issues

#### Port Already in Use

```bash
# Find process using port
lsof -i :8000

# Kill process
kill $(lsof -ti :8000)

# Use different port
API_PORT=8080 python run.py --dev
```

#### Permission Issues

```bash
# Fix file permissions
chmod +x run.py
chmod -R 755 src/

# Fix model directory permissions
sudo chown -R $USER:$USER models/
```

---

## Verification & Testing

### Installation Verification

```bash
# Test API endpoints
curl http://localhost:8000/
curl http://localhost:8000/health
curl http://localhost:8000/models

# Test inference
curl -X POST http://localhost:8000/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "onnx-model", "messages": [{"role": "user", "content": "Hello"}]}'
```

### Performance Testing

```bash
# Load testing with Apache Bench
ab -n 100 -c 10 http://localhost:8000/health

# Load testing with curl
for i in {1..10}; do
  curl -s -o /dev/null -w "%{time_total}\n" http://localhost:8000/
done
```

### Configuration Testing

```bash
# Validate configuration
python -c "from src.core.config import settings; print('Config valid')"

# Test model loading
python -c "
from src.core.inference_engine import inference_engine
import asyncio
asyncio.run(inference_engine.initialize())
print('Model loaded successfully')
"
```

---

Untuk informasi troubleshooting lebih lanjut, lihat [troubleshooting guide](./troubleshooting.md).