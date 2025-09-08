# ONNX Inference API

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.116+-green.svg)](https://fastapi.tiangolo.com)
[![ONNX Runtime](https://img.shields.io/badge/ONNX%20Runtime-1.20+-orange.svg)](https://onnxruntime.ai/)

**High-Performance OpenAI-Compatible ONNX Inference API** yang dibangun dengan FastAPI dan ONNX Runtime. API ini menyediakan endpoint yang kompatibel dengan OpenAI untuk inferensi model ONNX dengan performa tinggi, caching Redis, rate limiting, dan multi-device support.

## ✨ Fitur Utama

- **🚀 OpenAI Compatible**: Drop-in replacement untuk OpenAI API dengan endpoint standar
- **⚡ High Performance**: Dioptimalkan dengan ONNX Runtime untuk inferensi cepat
- **🔄 Multi-Device Support**: Deteksi otomatis dan optimalisasi untuk CPU, CUDA, CoreML
- **🗄️ Redis Caching**: Sistem cache cerdas untuk meningkatkan performa
- **🛡️ Rate Limiting**: Pembatasan request dengan multiple time windows
- **📊 Monitoring**: Health checks dan metrics untuk production monitoring
- **🔧 Configurable**: Konfigurasi berbasis environment variable
- **🌐 Async First**: Dibangun dengan async/await untuk concurrency tinggi
- **🐳 Docker Ready**: Enterprise-grade containerization dengan multi-stage builds
- **☸️ Kubernetes Support**: Complete Kubernetes manifests untuk production deployment

## 🔌 API Endpoints

### Core Endpoints
- **`POST /chat/completions`** - Chat completions dengan streaming support
- **`POST /completions`** - Text completions (legacy OpenAI format)
- **`POST /responses`** - Response generation (new OpenAI endpoint)
- **`GET /models`** - List model yang tersedia
- **`GET /models/{model_id}`** - Detail model dan parameter

### Monitoring & Health
- **`GET /`** - API root dengan informasi sistem
- **`GET /health`** - Health check endpoint
- **`GET /ready`** - Readiness probe untuk Kubernetes
- **`GET /ping`** - Simple connectivity test
- **`GET /metrics/cache`** - Cache statistics dan performance metrics

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Redis server (untuk caching)
- ONNX model file

### Instalasi Cepat

#### Option 1: Docker (Recommended)

```bash
# Clone repository
git clone <repository-url>
cd onnx-inference

# Using Docker Compose (easiest)
docker-compose up -d

# Check logs
docker-compose logs -f onnx-api

# API ready at http://localhost:8000
```

#### Option 2: Manual Installation

```bash
# Clone repository
git clone <repository-url>
cd onnx-inference

# Buat virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup environment variables
cp .env.example .env
# Edit .env sesuai kebutuhan

# Jalankan server development
python run.py --dev
```

Server akan berjalan di `http://localhost:8000`

### Docker Deployment Options

```bash
# Development environment
docker-compose up -d

# Production environment (multi-worker)
docker-compose -f docker-compose.prod.yml up -d

# GPU-enabled deployment (requires NVIDIA Docker)
docker-compose -f docker-compose.gpu.yml up -d

# Kubernetes deployment
kubectl apply -f k8s/
```

### Contoh Penggunaan API

#### Chat Completion

```bash
curl -X POST "http://localhost:8000/chat/completions" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "onnx-model",
    "messages": [
      {"role": "user", "content": "Hello, how are you?"}
    ],
    "temperature": 0.7,
    "max_tokens": 150
  }'
```

#### Streaming Chat Completion

```bash
curl -X POST "http://localhost:8000/chat/completions" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "onnx-model",
    "messages": [
      {"role": "user", "content": "Tell me a story"}
    ],
    "stream": true,
    "temperature": 1.0
  }'
```

#### Text Completion

```bash
curl -X POST "http://localhost:8000/completions" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "onnx-model",
    "prompt": "The future of artificial intelligence is",
    "max_tokens": 100,
    "temperature": 0.8
  }'
```

## 🏗️ Struktur Proyek

```
onnx-inference/
├── run.py                 # Server runner (development & production)
├── requirements.txt       # Python dependencies  
├── requirements-gpu.txt   # GPU-specific dependencies
├── .env                   # Environment configuration
├── docs/                  # Dokumentasi lengkap
└── src/
    ├── main.py           # FastAPI application
    ├── core/             # Core functionality
    │   ├── config.py     # Configuration management
    │   ├── inference_engine.py  # ONNX model inference
    │   ├── openai_models.py     # OpenAI-compatible models
    │   └── redis_cache.py       # Redis caching layer
    ├── api/              # API layer
    │   ├── routes.py     # API endpoints
    │   └── rate_limiter.py      # Rate limiting middleware
    └── utils/            # Utility functions
        └── device_detector.py   # Hardware detection
```

## 🔧 Konfigurasi

API dikonfigurasi menggunakan environment variables. File `.env` berisi semua konfigurasi yang tersedia:

### Core Configuration
- `API_HOST=0.0.0.0` - Host address
- `API_PORT=8000` - Port number  
- `MODEL_PATH=/models/model.onnx` - Path ke ONNX model
- `MODEL_DEVICE=auto` - Device untuk inference (auto/cpu/cuda/coreml)

### OpenAI Compatibility
- `DEFAULT_MODEL_NAME=onnx-model` - Nama model default
- `MAX_TOKENS=4096` - Maximum tokens per response
- `DEFAULT_TEMPERATURE=0.7` - Default temperature
- `DEFAULT_TOP_P=1.0` - Default top-p value

### Redis Caching
- `REDIS_HOST=localhost` - Redis host
- `REDIS_PORT=6379` - Redis port
- `REDIS_DB=0` - Redis database number
- `REDIS_CACHE_TTL=3600` - Cache TTL in seconds

### Rate Limiting
- `RATE_LIMIT_ENABLED=true` - Enable rate limiting
- `RATE_LIMIT_REQUESTS_PER_MINUTE=60` - Requests per minute
- `RATE_LIMIT_REQUESTS_PER_HOUR=1000` - Requests per hour

Lihat [docs/configuration.md](./docs/configuration.md) untuk dokumentasi lengkap semua parameter.

## 🚀 Deployment

### Development Mode

```bash
python run.py --dev
```

### Production Mode (Uvicorn)

```bash
python run.py --server uvicorn
```

### Production Mode (Gunicorn)

```bash
python run.py --server gunicorn --production
```

### Docker Deployment

```bash
# Build image
docker build -t onnx-inference-api .

# Run container
docker run -p 8000:8000 \
  -v /path/to/models:/models \
  -e MODEL_PATH=/models/your-model.onnx \
  onnx-inference-api
```

## 📊 Performance & Monitoring

### Device Optimization
API secara otomatis mendeteksi dan mengoptimalkan untuk:
- **CPU**: Optimalisasi multi-threading
- **CUDA**: GPU acceleration untuk NVIDIA cards
- **CoreML**: Apple Silicon optimization (M1/M2/M3)

### Caching Strategy
- **Redis Cache**: Menyimpan response identik untuk mengurangi compute
- **Model Cache**: KV cache untuk model LLM
- **Smart Invalidation**: TTL-based dan conditional invalidation

### Monitoring Features
- Health checks untuk dependencies
- Performance metrics dan statistics
- Request/response logging
- Error tracking dan reporting

## 🔗 Integration

### OpenAI Client Libraries

API ini kompatibel dengan semua OpenAI client libraries:

**Python (openai)**
```python
import openai

client = openai.OpenAI(
    base_url="http://localhost:8000",
    api_key="not-required"  # API tidak memerlukan auth
)

response = client.chat.completions.create(
    model="onnx-model",
    messages=[{"role": "user", "content": "Hello!"}],
    temperature=0.7
)
```

**Node.js (openai)**
```javascript
import OpenAI from 'openai';

const openai = new OpenAI({
  baseURL: 'http://localhost:8000',
  apiKey: 'not-required'
});

const response = await openai.chat.completions.create({
  model: 'onnx-model',
  messages: [{ role: 'user', content: 'Hello!' }]
});
```

### HTTP Clients
Karena menggunakan REST API standar, dapat diintegrasikan dengan HTTP client apapun (curl, Postman, etc.).

## 🧪 Testing

```bash
# Jalankan test suite
python test_api.py

# Test specific endpoints
curl http://localhost:8000/health
curl http://localhost:8000/models
```

## 📖 Dokumentasi Lengkap

- **[API Reference](./docs/api.md)** - Dokumentasi lengkap semua endpoints
- **[Configuration Guide](./docs/configuration.md)** - Panduan konfigurasi detail
- **[Installation & Deployment](./docs/installation.md)** - Panduan instalasi dan deployment
- **[Performance Tuning](./docs/performance.md)** - Optimalisasi performa
- **[Troubleshooting](./docs/troubleshooting.md)** - Panduan troubleshooting

### API Documentation
Ketika server berjalan, dokumentasi interaktif tersedia di:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI Schema**: `http://localhost:8000/openapi.json`

## 🛠️ Tech Stack

- **[FastAPI](https://fastapi.tiangolo.com/)** - Modern, fast web framework
- **[ONNX Runtime](https://onnxruntime.ai/)** - Cross-platform ML inferencing  
- **[Redis](https://redis.io/)** - In-memory caching dan data structure store
- **[Pydantic](https://pydantic.dev/)** - Data validation dan settings management
- **[Uvicorn](https://www.uvicorn.org/)** / **[Gunicorn](https://gunicorn.org/)** - ASGI server

## 🤝 Contributing

1. Fork repository ini
2. Buat feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push ke branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

Project ini dilisensikan under MIT License - lihat [LICENSE](LICENSE) file untuk detail.

## 🆘 Support

Jika ada pertanyaan atau masalah:

1. Check [dokumentasi lengkap](./docs/)
2. Baca [troubleshooting guide](./docs/troubleshooting.md)
3. Open GitHub issue untuk bug reports atau feature requests
4. Check existing issues untuk solusi yang mungkin sudah ada

## 🔄 Updates & Changelog

- **v1.0.0** (Latest): Initial release dengan OpenAI compatibility dan multi-device support
- Lihat [CHANGELOG.md](CHANGELOG.md) untuk detail perubahan

---

**Built with ❤️ using ONNX Runtime and FastAPI**