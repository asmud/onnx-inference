# Troubleshooting Guide

Panduan lengkap untuk mengatasi masalah umum pada ONNX Inference API.

## Quick Diagnostics

### Health Check Commands

```bash
# Basic connectivity
curl http://localhost:8000/ping

# Comprehensive health check
curl http://localhost:8000/health

# Service readiness
curl http://localhost:8000/ready

# API information
curl http://localhost:8000/
```

### Configuration Validation

```bash
# Validate configuration
python -c "from src.core.config import settings; print('✓ Configuration valid')"

# Check environment variables
env | grep -E "(API_|MODEL_|REDIS_|LOG_)"

# Test model loading
python -c "
from src.core.inference_engine import inference_engine
import asyncio
asyncio.run(inference_engine.initialize())
print('✓ Model loaded successfully')
"
```

### Log Analysis

```bash
# View recent logs
tail -f logs/app.log

# Search for errors
grep -i error logs/app.log

# Search for specific timeframe
grep "2024-01-15 10:" logs/app.log
```

---

## Common Issues

### 1. Server Won't Start

#### Symptoms
- Server fails to start
- Port binding errors
- Import errors

#### Diagnostics

```bash
# Check port availability
lsof -i :8000

# Check Python imports
python -c "import fastapi, onnxruntime, redis; print('✓ Core dependencies OK')"

# Validate Python version
python --version  # Should be 3.8+
```

#### Solutions

**Port Already in Use:**
```bash
# Find process using port
lsof -i :8000

# Kill process
kill $(lsof -ti :8000)

# Or use different port
API_PORT=8080 python run.py --dev
```

**Missing Dependencies:**
```bash
# Reinstall dependencies
pip install --upgrade -r requirements.txt

# Check for conflicts
pip check
```

**Permission Issues:**
```bash
# Fix permissions
chmod +x run.py
sudo chown -R $USER:$USER .
```

**Python Version Issues:**
```bash
# Use specific Python version
python3.11 -m venv venv
source venv/bin/activate
```

---

### 2. Model Loading Failures

#### Symptoms
- Model not found errors
- ONNX Runtime initialization failures
- Device detection issues

#### Diagnostics

```bash
# Check model file
ls -la models/
file models/your-model.onnx

# Test ONNX Runtime
python -c "
import onnxruntime as ort
session = ort.InferenceSession('models/your-model.onnx')
print('✓ Model loads successfully')
"

# Check available providers
python -c "
import onnxruntime as ort
print('Available providers:', ort.get_available_providers())
"
```

#### Solutions

**Model File Not Found:**
```bash
# Check model path
MODEL_PATH=./models/correct-model.onnx

# Verify file exists
ls -la $MODEL_PATH

# Check permissions
chmod 644 models/*.onnx
```

**ONNX Runtime Provider Issues:**
```bash
# Force CPU provider
MODEL_DEVICE=cpu
MODEL_PROVIDERS=CPUExecutionProvider

# For GPU issues, test CUDA
python -c "
import torch
print('CUDA available:', torch.cuda.is_available())
print('CUDA version:', torch.version.cuda)
"
```

**Device Detection Problems:**
```bash
# Manual device selection
MODEL_DEVICE=cpu  # or cuda, coreml

# Check system capabilities
python -c "
from src.utils.device_detector import get_device_detector
detector = get_device_detector()
print('Device info:', detector.get_device_info())
"
```

**Memory Issues:**
```bash
# Reduce cache size
MODEL_CACHE_SIZE=64

# Monitor memory usage
free -h
top -p $(pgrep -f python)
```

---

### 3. Redis Connection Issues

#### Symptoms
- Redis connection failures
- Cache not working
- Timeout errors

#### Diagnostics

```bash
# Test Redis connectivity
redis-cli ping

# Check Redis status
sudo systemctl status redis

# Test connection parameters
redis-cli -h localhost -p 6379 -n 0 ping

# Check Redis configuration
redis-cli config get "*"
```

#### Solutions

**Redis Not Running:**
```bash
# Start Redis service
sudo systemctl start redis
sudo systemctl enable redis

# Or with Docker
docker run -d --name redis -p 6379:6379 redis:7-alpine
```

**Connection Parameters Wrong:**
```bash
# Check configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=  # Empty for local development
```

**Network Issues:**
```bash
# Test network connectivity
telnet localhost 6379

# Check firewall
sudo ufw status
sudo iptables -L | grep 6379
```

**Authentication Issues:**
```bash
# Set correct password
REDIS_PASSWORD=your-redis-password

# Or disable auth for development
redis-cli config set requirepass ""
```

**Timeout Issues:**
```bash
# Increase timeout
REDIS_TIMEOUT=10.0

# Check Redis performance
redis-cli --latency-history -h localhost -p 6379
```

---

### 4. API Request Failures

#### Symptoms
- HTTP 500 errors
- Request timeouts
- Invalid responses

#### Diagnostics

```bash
# Test basic endpoint
curl -v http://localhost:8000/

# Test chat completions
curl -X POST http://localhost:8000/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "onnx-model",
    "messages": [{"role": "user", "content": "test"}]
  }'

# Check server logs
tail -f logs/app.log

# Monitor resource usage
htop
```

#### Solutions

**Request Timeout:**
```bash
# Increase timeouts
REQUEST_TIMEOUT=120
MODEL_TIMEOUT=60

# Reduce model complexity
MODEL_MAX_BATCH_SIZE=8
MAX_TOKENS=512
```

**Memory Errors:**
```bash
# Reduce concurrent requests
MAX_CONCURRENT_REQUESTS=20

# Optimize cache
MODEL_CACHE_SIZE=128
REDIS_CACHE_TTL=300
```

**Invalid Request Format:**
```bash
# Check request format
curl -X POST http://localhost:8000/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "onnx-model",
    "messages": [
      {"role": "user", "content": "Hello"}
    ]
  }'
```

**Rate Limiting:**
```bash
# Disable rate limiting for testing
RATE_LIMIT_ENABLED=false

# Or increase limits
RATE_LIMIT_REQUESTS_PER_MINUTE=1000
```

---

### 5. Performance Issues

#### Symptoms
- Slow response times
- High CPU/memory usage
- Request queuing

#### Diagnostics

```bash
# Monitor performance
htop
iostat 1
nvidia-smi  # For GPU

# Check API performance
curl -w "@curl-format.txt" -o /dev/null -s http://localhost:8000/health

# Load testing
ab -n 100 -c 10 http://localhost:8000/health
```

#### Solutions

**High CPU Usage:**
```bash
# Optimize threading
export OMP_NUM_THREADS=8
export MKL_NUM_THREADS=8

# Reduce concurrent processing
MAX_CONCURRENT_REQUESTS=20
API_WORKERS=4
```

**High Memory Usage:**
```bash
# Reduce cache sizes
MODEL_CACHE_SIZE=64
REDIS_CACHE_TTL=300

# Limit batch size
MODEL_MAX_BATCH_SIZE=8
```

**Slow Inference:**
```bash
# Use appropriate device
MODEL_DEVICE=cuda  # For GPU acceleration
MODEL_DEVICE=coreml  # For Apple Silicon

# Optimize model settings
DEFAULT_TEMPERATURE=0.0  # Faster inference
MAX_TOKENS=256  # Limit response length
```

**Network Bottlenecks:**
```bash
# Optimize connection handling
KEEPALIVE_TIMEOUT=2
REQUEST_TIMEOUT=30

# Enable caching
REDIS_CACHE_TTL=3600
```

---

### 6. Development Issues

#### Symptoms
- Auto-reload not working
- Debug logs not showing
- Hot reload errors

#### Solutions

**Auto-reload Issues:**
```bash
# Enable development mode
python run.py --dev

# Or manually
API_RELOAD=true
LOG_LEVEL=DEBUG
python run.py
```

**Debug Logging:**
```bash
# Set debug level
LOG_LEVEL=DEBUG
LOG_FORMAT=text

# Check log output
tail -f logs/app.log
```

**File Watching Issues:**
```bash
# Increase file watch limits (Linux)
echo fs.inotify.max_user_watches=524288 | sudo tee -a /etc/sysctl.conf
sudo sysctl -p
```

---

## Deployment Issues

### 1. Docker Issues

#### Container Won't Start

```bash
# Check container logs
docker logs onnx-api

# Inspect container
docker inspect onnx-api

# Debug interactively
docker run -it --entrypoint /bin/bash onnx-inference-api
```

#### Volume Mount Issues

```bash
# Check volume permissions
ls -la models/
sudo chown -R 1000:1000 models/

# Fix Docker volume mounts
docker run -v $(pwd)/models:/app/models:ro onnx-inference-api
```

#### Network Issues

```bash
# Check port mapping
docker ps -a

# Test network connectivity
docker run --rm --net container:onnx-api nicolaka/netshoot ss -tuln
```

### 2. Kubernetes Issues

#### Pod Won't Start

```bash
# Check pod status
kubectl get pods -n onnx-inference
kubectl describe pod <pod-name> -n onnx-inference

# Check logs
kubectl logs <pod-name> -n onnx-inference

# Debug interactively
kubectl exec -it <pod-name> -n onnx-inference -- /bin/bash
```

#### ConfigMap Issues

```bash
# Verify ConfigMap
kubectl get configmap onnx-inference-config -n onnx-inference -o yaml

# Update ConfigMap
kubectl apply -f configmap.yaml
kubectl rollout restart deployment onnx-inference-api -n onnx-inference
```

#### Persistent Volume Issues

```bash
# Check PV/PVC status
kubectl get pv,pvc -n onnx-inference

# Check volume mounts
kubectl describe pod <pod-name> -n onnx-inference | grep -A 10 "Mounts:"
```

---

## Error Code Reference

### HTTP Status Codes

| Code | Meaning | Common Causes | Solutions |
|------|---------|---------------|-----------|
| 400 | Bad Request | Invalid JSON, missing parameters | Check request format |
| 404 | Not Found | Wrong endpoint, model not found | Verify URL and model ID |
| 429 | Rate Limited | Too many requests | Reduce request rate or increase limits |
| 500 | Internal Error | Server error, model failure | Check logs and configuration |
| 503 | Service Unavailable | Service not ready, dependencies down | Wait for startup or fix dependencies |

### Application Errors

#### Model Loading Errors

```python
# Error: Model file not found
FileNotFoundError: [Errno 2] No such file or directory: '/models/model.onnx'
```
**Solution:** Check MODEL_PATH and verify file exists

```python
# Error: Unsupported ONNX version
onnxruntime.capi.onnxruntime_pybind11_state.InvalidArgument: 
[ONNXRuntimeError] : 1 : FAIL : Load model from /models/model.onnx failed
```
**Solution:** Update ONNX Runtime or convert model to supported version

#### Redis Connection Errors

```python
# Error: Redis connection refused
redis.exceptions.ConnectionError: Error 111 connecting to localhost:6379. Connection refused.
```
**Solution:** Start Redis service or check connection parameters

```python
# Error: Redis timeout
redis.exceptions.TimeoutError: Timeout reading from socket
```
**Solution:** Increase REDIS_TIMEOUT or check Redis performance

#### Configuration Errors

```python
# Error: Invalid configuration
pydantic.error_wrappers.ValidationError: 1 validation error for Settings
API_PORT
  field required (type=value_error.missing)
```
**Solution:** Check environment variables and .env file

---

## Debugging Tools

### Built-in Debugging

```bash
# Enable debug mode
LOG_LEVEL=DEBUG
PROFILE_ENABLED=true
python run.py --dev

# Use Python debugger
python -m pdb run.py --dev
```

### External Tools

#### System Monitoring

```bash
# Process monitoring
htop
ps aux | grep python

# Memory monitoring
free -h
vmstat 1

# Disk I/O
iotop
iostat -x 1

# Network monitoring
netstat -tulpn | grep :8000
ss -tuln | grep :8000
```

#### Application Monitoring

```bash
# HTTP request debugging
curl -v http://localhost:8000/health

# Load testing
ab -n 100 -c 10 http://localhost:8000/
wrk -t12 -c400 -d30s http://localhost:8000/

# API testing
python test_api.py
pytest tests/
```

### Performance Profiling

```bash
# Python profiling
python -m cProfile -s cumulative run.py --dev

# Memory profiling
pip install memory-profiler
python -m memory_profiler run.py --dev

# Line profiling  
pip install line_profiler
kernprof -l -v run.py
```

---

## Getting Help

### Information to Collect

When reporting issues, please include:

1. **System Information**
   ```bash
   uname -a
   python --version
   pip list | grep -E "(fastapi|onnxruntime|redis)"
   ```

2. **Configuration**
   ```bash
   # Sanitized .env (remove passwords)
   cat .env | grep -v PASSWORD
   ```

3. **Logs**
   ```bash
   # Recent logs
   tail -100 logs/app.log
   
   # Error logs
   grep -i error logs/app.log | tail -20
   ```

4. **Error Details**
   - Full error message and stack trace
   - Steps to reproduce
   - Expected vs actual behavior

### Community Resources

- **GitHub Issues**: Report bugs and feature requests
- **Documentation**: Check docs/ directory for detailed guides
- **API Reference**: Interactive docs at `/docs` when server is running

### Professional Support

For production deployments requiring professional support:
- Performance optimization consulting
- Custom model integration
- Enterprise deployment assistance
- SLA-backed support contracts

---

## Preventive Measures

### Regular Maintenance

```bash
# Update dependencies
pip list --outdated
pip install --upgrade -r requirements.txt

# Clean logs
find logs/ -name "*.log" -mtime +7 -delete

# Monitor disk space
df -h

# Check Redis memory usage
redis-cli info memory
```

### Health Monitoring

```bash
# Setup monitoring script
#!/bin/bash
# health_monitor.sh

while true; do
    if ! curl -f http://localhost:8000/health >/dev/null 2>&1; then
        echo "$(date): Health check failed" >> monitoring.log
        # Add alerting here
    fi
    sleep 60
done
```

### Backup Procedures

```bash
# Backup configuration
cp .env .env.backup-$(date +%Y%m%d)

# Backup models
tar -czf models-backup-$(date +%Y%m%d).tar.gz models/

# Backup logs
tar -czf logs-backup-$(date +%Y%m%d).tar.gz logs/
```

---

**Note:** If you encounter issues not covered in this guide, please check the [GitHub issues](https://github.com/your-org/onnx-inference-api/issues) for similar problems or create a new issue with detailed information.