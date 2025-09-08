# ONNX Inference API - Docker Deployment Guide

Panduan lengkap untuk deploying ONNX Inference API menggunakan Docker dan Kubernetes dengan konfigurasi production-ready.

## 📋 Daftar Isi

- [Arsitektur Docker](#arsitektur-docker)
- [Quick Start](#quick-start)
- [Docker Build](#docker-build)
- [Docker Compose](#docker-compose)
- [Kubernetes Deployment](#kubernetes-deployment)
- [Production Deployment](#production-deployment)
- [Monitoring & Logging](#monitoring--logging)

## 🏗️ Arsitektur Docker

### Multi-Stage Build
```
Builder Stage (python:3.11-slim)
├── Install system dependencies
├── Create virtual environment
├── Install Python packages
└── Build optimizations

Runtime Stage (python:3.11-slim)
├── Copy virtual environment
├── Create non-root user
├── Security hardening
└── Production optimizations
```

### Images yang Tersedia
- **`onnx-inference:latest`** - CPU version (standard)
- **`onnx-inference:gpu-latest`** - NVIDIA GPU version
- **`onnx-inference:prod`** - Production optimized

## 🚀 Quick Start

### 1. Development dengan Docker Compose
```bash
# Clone repository
git clone <repository>
cd onnx-inference

# Start dengan Docker Compose
docker-compose up -d

# Check logs
docker-compose logs -f onnx-api

# Stop services
docker-compose down
```

### 2. GPU Support
```bash
# GPU-enabled deployment
docker-compose -f docker-compose.gpu.yml up -d

# Verify GPU access
docker exec -it onnx-inference-api-gpu nvidia-smi
```

### 3. Production Deployment
```bash
# Production environment
docker-compose -f docker-compose.prod.yml up -d

# Scale API instances
docker-compose -f docker-compose.prod.yml up -d --scale onnx-api=3
```

## 🔧 Docker Build

### Manual Build Commands

```bash
# CPU Version
docker build -t onnx-inference:cpu .

# GPU Version
docker build -f Dockerfile.gpu -t onnx-inference:gpu .

# Production Build dengan cache
docker build \
  --build-arg BUILDKIT_INLINE_CACHE=1 \
  --cache-from onnx-inference:latest \
  -t onnx-inference:prod .
```

### Build Arguments
```bash
# Custom build dengan arguments
docker build \
  --build-arg PYTHON_VERSION=3.11 \
  --build-arg ONNX_VERSION=1.20.0 \
  --build-arg WORKERS=4 \
  -t onnx-inference:custom .
```

## 🐳 Docker Compose

### Configuration Files

| File | Purpose | Environment |
|------|---------|-------------|
| `docker-compose.yml` | Development | Local development |
| `docker-compose.prod.yml` | Production | Production deployment |
| `docker-compose.gpu.yml` | GPU Support | NVIDIA GPU servers |

### Environment Variables

#### Development (.env)
```bash
# API Configuration
API_PORT=8000
API_WORKERS=1

# Redis Configuration
REDIS_PASSWORD=redis123

# Model Configuration  
MODEL_PATH=./models/model.onnx
MODEL_DEVICE=auto
```

#### Production (.env.prod)
```bash
# API Configuration
API_PORT=8000
API_WORKERS=4
MEMORY_LIMIT=4G
CPU_LIMIT=2.0

# Security
REDIS_PASSWORD=your-secure-password
CORS_ENABLED=false
TRUSTED_IPS=10.0.0.0/8,172.16.0.0/12

# Storage
MODEL_VOLUME_PATH=/data/models
LOG_DATA_PATH=/data/logs
REDIS_DATA_PATH=/data/redis
```

### Service Management

```bash
# Start specific services
docker-compose up -d redis
docker-compose up -d onnx-api

# View logs
docker-compose logs -f --tail=100 onnx-api
docker-compose logs -f redis

# Scale services
docker-compose up -d --scale onnx-api=3

# Health check
docker-compose exec onnx-api /app/entrypoint.sh health-check

# Run tests
docker-compose exec onnx-api python -m pytest test_api.py -v
```

## ☸️ Kubernetes Deployment

### 1. Namespace & Resources
```bash
# Create namespace
kubectl apply -f k8s/namespace.yaml

# Create secrets (update with your values)
kubectl apply -f k8s/secrets.yaml

# Create ConfigMaps
kubectl apply -f k8s/configmap.yaml

# Create RBAC
kubectl apply -f k8s/rbac.yaml
```

### 2. Storage & Services
```bash
# Create PVCs
kubectl apply -f k8s/pvc.yaml

# Create Services
kubectl apply -f k8s/service.yaml

# Create Ingress (optional)
kubectl apply -f k8s/ingress.yaml
```

### 3. Deployments & Scaling
```bash
# Deploy applications
kubectl apply -f k8s/deployment.yaml

# Setup autoscaling
kubectl apply -f k8s/hpa.yaml

# Check deployment status
kubectl get pods -n onnx-inference
kubectl describe deployment onnx-inference-api -n onnx-inference

# View logs
kubectl logs -f deployment/onnx-inference-api -n onnx-inference
```

### 4. Scaling & Updates

```bash
# Manual scaling
kubectl scale deployment onnx-inference-api --replicas=5 -n onnx-inference

# Rolling update
kubectl set image deployment/onnx-inference-api \
  onnx-inference-api=onnx-inference:v2.0.0 -n onnx-inference

# Check rollout status
kubectl rollout status deployment/onnx-inference-api -n onnx-inference

# Rollback if needed
kubectl rollout undo deployment/onnx-inference-api -n onnx-inference
```

## 🏭 Production Deployment

### Security Best Practices

1. **Container Security**
   ```bash
   # Run security scan
   docker scout cves onnx-inference:latest
   
   # Check for vulnerabilities
   trivy image onnx-inference:latest
   ```

2. **Secrets Management**
   ```bash
   # Use external secrets
   kubectl create secret generic redis-secret \
     --from-literal=password=$(openssl rand -base64 32)
   
   # Mount secrets securely
   kubectl patch deployment onnx-inference-api \
     --patch '{"spec":{"template":{"spec":{"securityContext":{"runAsNonRoot":true}}}}}'
   ```

3. **Network Security**
   ```bash
   # Create network policies
   kubectl apply -f k8s/network-policy.yaml
   
   # Enable mTLS with Istio
   kubectl label namespace onnx-inference istio-injection=enabled
   ```

### Resource Optimization

1. **Resource Requests & Limits**
   ```yaml
   resources:
     requests:
       memory: "1Gi"
       cpu: "500m"
     limits:
       memory: "2Gi" 
       cpu: "1000m"
   ```

2. **Storage Classes**
   ```bash
   # High-performance storage for models
   kubectl apply -f - <<EOF
   apiVersion: storage.k8s.io/v1
   kind: StorageClass
   metadata:
     name: fast-ssd
   provisioner: kubernetes.io/aws-ebs
   parameters:
     type: gp3
     iops: "3000"
   EOF
   ```

### Monitoring Setup

1. **Prometheus Integration**
   ```bash
   # Add monitoring labels
   kubectl label pods -l app=onnx-inference-api prometheus.io/scrape=true
   kubectl label pods -l app=onnx-inference-api prometheus.io/port=8000
   ```

2. **Logging Configuration**
   ```bash
   # Structured logging
   kubectl set env deployment/onnx-inference-api \
     LOG_FORMAT=json \
     LOG_LEVEL=INFO
   
   # Log aggregation
   kubectl apply -f k8s/fluentd-config.yaml
   ```

## 📊 Monitoring & Logging

### Health Checks

```bash
# Container health
docker exec onnx-api curl -f http://localhost:8000/health

# Kubernetes health
kubectl get pods -n onnx-inference
kubectl describe pod <pod-name> -n onnx-inference

# Application metrics
curl http://localhost:8000/health | jq .
```

### Log Management

```bash
# Docker logs
docker logs -f --tail=100 onnx-inference-api

# Kubernetes logs
kubectl logs -f deployment/onnx-inference-api -n onnx-inference --all-containers

# Log aggregation with ELK
kubectl apply -f k8s/logging/
```

### Performance Monitoring

```bash
# Resource usage
docker stats onnx-inference-api

# Kubernetes metrics
kubectl top pods -n onnx-inference
kubectl top nodes

# Custom metrics
curl http://localhost:8000/metrics
```

## 🚨 Troubleshooting

### Common Issues

1. **Container Won't Start**
   ```bash
   # Check logs
   docker logs onnx-inference-api
   
   # Debug with shell
   docker run -it --entrypoint=/bin/bash onnx-inference:latest
   
   # Check permissions
   docker exec -it onnx-api ls -la /app/
   ```

2. **GPU Not Detected**
   ```bash
   # Check NVIDIA runtime
   docker run --rm --gpus all nvidia/cuda:12.2-base nvidia-smi
   
   # Verify Docker GPU support
   docker run --rm --gpus all onnx-inference:gpu python -c "import onnxruntime; print(onnxruntime.get_available_providers())"
   ```

3. **Redis Connection Issues**
   ```bash
   # Test Redis connectivity
   docker exec -it onnx-api python -c "import redis; r=redis.Redis(host='redis', port=6379); print(r.ping())"
   
   # Check network connectivity
   docker exec -it onnx-api nc -zv redis 6379
   ```

4. **Performance Issues**
   ```bash
   # Check resource usage
   docker exec -it onnx-api htop
   
   # Monitor API performance
   watch -n 1 'curl -s http://localhost:8000/health | jq .performance'
   
   # Profile application
   docker exec -it onnx-api python -m cProfile run.py
   ```

## 📚 Additional Resources

- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)
- [Kubernetes Production Best Practices](https://kubernetes.io/docs/setup/best-practices/)
- [ONNX Runtime Optimization](https://onnxruntime.ai/docs/performance/)
- [FastAPI Deployment Guide](https://fastapi.tiangolo.com/deployment/)

## 🔧 Support

Untuk dukungan teknis dan pertanyaan:
- Buka issue di GitHub repository
- Review documentation lengkap di folder `docs/`
- Check troubleshooting guide di `docs/troubleshooting.md`