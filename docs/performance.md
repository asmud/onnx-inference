# Performance Tuning Guide

Panduan optimalisasi performa ONNX Inference API untuk berbagai skenario deployment.

## Performance Overview

ONNX Inference API didesain untuk high-performance inference dengan berbagai optimalisasi:

- **ONNX Runtime** dengan multi-provider support (CPU, CUDA, CoreML)
- **Asynchronous processing** dengan FastAPI
- **Redis caching** untuk response deduplication
- **Connection pooling** dan resource management
- **Multi-device support** dengan automatic detection

---

## Hardware Optimization

### CPU Optimization

#### Threading Configuration

```bash
# Environment variables untuk CPU optimization
export OMP_NUM_THREADS=8          # OpenMP threads
export MKL_NUM_THREADS=8          # Intel MKL threads
export OPENBLAS_NUM_THREADS=8     # OpenBLAS threads
export VECLIB_MAXIMUM_THREADS=8   # macOS Accelerate framework
```

#### CPU Provider Settings

```bash
# .env configuration
MODEL_DEVICE=cpu
MODEL_PROVIDERS=CPUExecutionProvider
MODEL_MAX_BATCH_SIZE=32           # Optimize for CPU throughput
API_WORKERS=8                     # Match CPU cores
MAX_CONCURRENT_REQUESTS=64        # Higher concurrency for CPU
```

#### Intel CPU Optimizations

```bash
# Intel-specific optimizations
export KMP_AFFINITY=granularity=fine,verbose,compact,1,0
export KMP_BLOCKTIME=1
export KMP_SETTINGS=1
```

### GPU Optimization (NVIDIA CUDA)

#### CUDA Provider Settings

```bash
# .env configuration
MODEL_DEVICE=cuda
MODEL_PROVIDERS=CUDAExecutionProvider,CPUExecutionProvider
MODEL_CACHE_SIZE=512              # Larger cache for GPU memory
MODEL_MAX_BATCH_SIZE=16           # GPU batch optimization
API_WORKERS=4                     # Fewer workers for GPU
MAX_CONCURRENT_REQUESTS=32        # Balanced for GPU workload
```

#### CUDA Environment Variables

```bash
export CUDA_VISIBLE_DEVICES=0      # Use specific GPU
export CUDA_DEVICE_ORDER=PCI_BUS_ID
export CUDA_LAUNCH_BLOCKING=0      # Async CUDA kernels
export CUDA_CACHE_MAXSIZE=2147483648  # 2GB CUDA cache
```

#### Multiple GPU Setup

```bash
# For multi-GPU systems
export CUDA_VISIBLE_DEVICES=0,1,2,3

# Load balancing with multiple workers
API_WORKERS=4  # One worker per GPU
```

### Apple Silicon Optimization (M1/M2/M3)

#### CoreML Provider Settings

```bash
# .env configuration
MODEL_DEVICE=coreml
MODEL_PROVIDERS=CoreMLExecutionProvider,CPUExecutionProvider
MODEL_CACHE_SIZE=256              # Optimized for unified memory
MODEL_MAX_BATCH_SIZE=8            # CoreML batch optimization
API_WORKERS=4                     # Efficient core utilization
```

#### Metal Performance Shaders

```bash
# macOS-specific optimizations
export METAL_DEVICE_WRAPPER_TYPE=1
export METAL_PERFORMANCE_SHADERS_GRAPH=1
```

---

## Application-Level Optimization

### FastAPI Configuration

#### Uvicorn Optimization

```bash
# High-performance uvicorn settings
python run.py \
  --server uvicorn \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 1 \
  --loop asyncio \
  --http httptools \
  --lifespan on \
  --timeout-keep-alive 5 \
  --limit-max-requests 1000 \
  --limit-concurrency 50 \
  --backlog 2048
```

#### Gunicorn Optimization

```bash
# Production gunicorn settings
API_WORKERS=8                     # Calculated: (2 × CPU cores) + 1
API_HOST=0.0.0.0
API_PORT=8000

# Additional gunicorn settings via environment
export GUNICORN_WORKER_CONNECTIONS=1000
export GUNICORN_MAX_REQUESTS=1000
export GUNICORN_MAX_REQUESTS_JITTER=100
export GUNICORN_TIMEOUT=60
export GUNICORN_KEEPALIVE=5
```

### Async Configuration

```bash
# .env settings untuk async optimization
ASYNC_POOL_SIZE=200               # Larger pool for high concurrency
MAX_CONCURRENT_REQUESTS=100       # Higher limit for async processing
REQUEST_TIMEOUT=30                # Shorter timeout for responsiveness
KEEPALIVE_TIMEOUT=2               # Faster connection recycling
```

---

## Model Optimization

### Model Selection

#### Model Size vs Performance

```bash
# Small models (< 1GB) - High throughput
MODEL_MAX_BATCH_SIZE=64
MODEL_CACHE_SIZE=128
MAX_CONCURRENT_REQUESTS=100

# Medium models (1-5GB) - Balanced
MODEL_MAX_BATCH_SIZE=32
MODEL_CACHE_SIZE=256
MAX_CONCURRENT_REQUESTS=50

# Large models (> 5GB) - Quality focus
MODEL_MAX_BATCH_SIZE=8
MODEL_CACHE_SIZE=512
MAX_CONCURRENT_REQUESTS=20
```

### Model Caching

#### KV Cache Optimization

```bash
# LLM models dengan KV cache
MODEL_CACHE_SIZE=512              # MB, adjust based on available memory
DEFAULT_MAX_TOKENS=512            # Lower for better cache utilization
```

#### Model Loading Optimization

```bash
# Faster model loading
MODEL_TIMEOUT=60                  # Allow time for large models
MODEL_PROVIDERS=CPUExecutionProvider  # Single provider for consistency
```

### Quantization

#### ONNX Model Quantization

```python
# Pre-process model with quantization
import onnxruntime as ort
from onnxruntime.quantization import quantize_dynamic, QuantType

# Dynamic quantization untuk inference speed
quantize_dynamic(
    model_input="model.onnx",
    model_output="model_quantized.onnx", 
    weight_type=QuantType.QUInt8
)
```

Configuration untuk quantized models:

```bash
MODEL_PATH=./models/model_quantized.onnx
MODEL_DEVICE=cpu                  # Quantized models often best on CPU
MODEL_MAX_BATCH_SIZE=64          # Higher throughput with quantization
```

---

## Caching Optimization

### Redis Configuration

#### High-Performance Redis

```bash
# .env settings
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_MAX_CONNECTIONS=20          # Connection pooling
REDIS_TIMEOUT=1.0                 # Fast timeout
REDIS_CACHE_TTL=3600              # 1 hour cache
```

#### Redis Performance Tuning

```bash
# Redis server configuration (redis.conf)
maxmemory 2gb
maxmemory-policy allkeys-lru
timeout 0
tcp-keepalive 300
tcp-backlog 511

# Persistence (disable for pure cache)
save ""
appendonly no
```

#### Redis Cluster

```bash
# For high-availability caching
REDIS_HOST=redis-cluster.internal
REDIS_PORT=6379
REDIS_SSL=true
REDIS_MAX_CONNECTIONS=50
```

### Application Caching

#### Cache Strategy Optimization

```bash
# Aggressive caching
REDIS_CACHE_TTL=7200              # 2 hours

# Conservative caching
REDIS_CACHE_TTL=300               # 5 minutes

# Dynamic caching based on model
DEFAULT_TEMPERATURE=0.0           # Deterministic responses cache better
DEFAULT_TOP_P=0.5                 # Lower diversity = better cache hits
```

---

## Network Optimization

### Connection Handling

#### Keep-Alive Optimization

```bash
# .env settings
KEEPALIVE_TIMEOUT=2               # Fast connection recycling
REQUEST_TIMEOUT=30                # Prevent hung connections
MAX_CONCURRENT_REQUESTS=100       # Higher concurrency
```

#### Load Balancing

```nginx
# Nginx upstream configuration
upstream onnx_inference {
    least_conn;
    server 127.0.0.1:8000;
    server 127.0.0.1:8001;
    server 127.0.0.1:8002;
    server 127.0.0.1:8003;
    keepalive 32;
}

server {
    listen 80;
    server_name api.example.com;
    
    location / {
        proxy_pass http://onnx_inference;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_buffering off;
    }
}
```

### Rate Limiting Optimization

```bash
# Production rate limits
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS_PER_MINUTE=60
RATE_LIMIT_REQUESTS_PER_HOUR=1000
RATE_LIMIT_BURST_SIZE=10

# High-traffic optimization
RATE_LIMIT_REQUESTS_PER_MINUTE=200
RATE_LIMIT_REQUESTS_PER_HOUR=10000
RATE_LIMIT_BURST_SIZE=20
```

---

## Monitoring & Profiling

### Performance Monitoring

#### Built-in Metrics

```bash
# Enable performance monitoring
PROFILE_ENABLED=true
LOG_LEVEL=INFO

# Monitor cache performance
curl http://localhost:8000/metrics/cache
```

#### System Monitoring

```bash
# CPU usage monitoring
htop

# Memory monitoring
free -h
watch -n 1 "cat /proc/meminfo | grep -E '(MemTotal|MemFree|MemAvailable)'"

# GPU monitoring (NVIDIA)
watch -n 1 nvidia-smi

# I/O monitoring
iotop
```

### Profiling Tools

#### Python Profiling

```python
# Built-in profiling
import cProfile
import pstats

# Profile specific function
cProfile.run('your_function()', 'profile_stats')
stats = pstats.Stats('profile_stats')
stats.sort_stats('cumulative').print_stats(20)
```

#### Memory Profiling

```bash
# Install memory profiler
pip install memory-profiler

# Monitor memory usage
python -m memory_profiler run.py --dev
```

#### Network Profiling

```bash
# Monitor network connections
netstat -tulpn | grep :8000

# Monitor bandwidth
iftop -i eth0
```

---

## Benchmark Results

### Baseline Performance

#### CPU Performance (Intel i7-12700K)

```
Model Size: 1.2GB ONNX
Batch Size: 32
Workers: 8

Requests/sec: 145
Avg Response Time: 85ms
95th Percentile: 120ms
Memory Usage: 3.2GB
```

#### GPU Performance (NVIDIA RTX 4080)

```
Model Size: 1.2GB ONNX
Batch Size: 16
Workers: 4

Requests/sec: 280
Avg Response Time: 35ms
95th Percentile: 50ms
GPU Memory: 2.8GB
```

#### Apple Silicon (M2 Pro)

```
Model Size: 1.2GB ONNX
Batch Size: 8
Workers: 4

Requests/sec: 195
Avg Response Time: 52ms
95th Percentile: 75ms
Memory Usage: 2.1GB
```

### Load Testing

#### Apache Bench Tests

```bash
# Concurrent requests test
ab -n 1000 -c 50 -k http://localhost:8000/health
```

Results:
```
Requests per second: 2847.33 [#/sec]
Time per request: 17.560 [ms]
Transfer rate: 581.45 [Kbytes/sec]
```

#### Inference Load Test

```bash
# Chat completions load test
for i in {1..100}; do
  curl -X POST http://localhost:8000/chat/completions \
    -H "Content-Type: application/json" \
    -d '{"model": "onnx-model", "messages": [{"role": "user", "content": "Test"}]}' &
done
wait
```

---

## Performance Tuning Checklist

### Hardware Optimization
- [ ] Configure optimal thread counts for CPU
- [ ] Set appropriate CUDA environment variables
- [ ] Enable hardware-specific optimizations
- [ ] Monitor resource utilization

### Model Optimization  
- [ ] Choose appropriate model size for hardware
- [ ] Configure optimal batch sizes
- [ ] Enable model quantization if applicable
- [ ] Optimize cache settings

### Application Optimization
- [ ] Configure appropriate worker counts
- [ ] Tune async pool sizes
- [ ] Set optimal timeouts
- [ ] Enable connection keep-alive

### Caching Optimization
- [ ] Configure Redis for performance
- [ ] Set appropriate cache TTL
- [ ] Monitor cache hit rates
- [ ] Optimize cache key strategies

### Network Optimization
- [ ] Configure load balancing
- [ ] Optimize connection pooling  
- [ ] Set appropriate rate limits
- [ ] Monitor network latency

### Monitoring Setup
- [ ] Enable performance profiling
- [ ] Set up system monitoring
- [ ] Configure alerting
- [ ] Regular performance testing

---

## Common Performance Issues

### High Latency

**Symptoms:** Slow response times, high percentile latencies

**Solutions:**
```bash
# Reduce model size or increase hardware
MODEL_CACHE_SIZE=512
REQUEST_TIMEOUT=15

# Optimize caching
REDIS_CACHE_TTL=1800
DEFAULT_TEMPERATURE=0.1  # More deterministic = better cache
```

### High Memory Usage

**Symptoms:** OOM errors, memory warnings

**Solutions:**
```bash
# Reduce cache sizes
MODEL_CACHE_SIZE=128
REDIS_CACHE_TTL=300

# Limit concurrency
MAX_CONCURRENT_REQUESTS=20
MODEL_MAX_BATCH_SIZE=8
```

### Connection Timeouts

**Symptoms:** Connection refused, timeout errors

**Solutions:**
```bash
# Increase connection limits
MAX_CONCURRENT_REQUESTS=100
KEEPALIVE_TIMEOUT=10
REQUEST_TIMEOUT=60

# Load balancing
API_WORKERS=8
```

### Cache Misses

**Symptoms:** Low cache hit rates, redundant computations

**Solutions:**
```bash
# Increase cache TTL
REDIS_CACHE_TTL=7200

# Use more deterministic parameters
DEFAULT_TEMPERATURE=0.0
DEFAULT_TOP_P=0.5
```

---

Untuk troubleshooting lebih lanjut, lihat [troubleshooting guide](./troubleshooting.md).