# API Reference

Dokumentasi lengkap semua endpoints ONNX Inference API yang kompatibel dengan OpenAI.

## Base URL

```
http://localhost:8000
```

Ganti dengan URL server actual saat deployment.

## Authentication

API ini **tidak memerlukan authentication**. Access control dilakukan berdasarkan IP address dan rate limiting.

## Content Type

Semua request dan response menggunakan `Content-Type: application/json` kecuali streaming endpoints.

---

## Core Endpoints

### 1. Chat Completions

**Endpoint:** `POST /chat/completions`  
**Kompatibilitas:** OpenAI Chat Completions API  
**Deskripsi:** Membuat respons model untuk percakapan chat yang diberikan.

#### Request Body

```json
{
  "model": "onnx-model",
  "messages": [
    {
      "role": "system",
      "content": "You are a helpful assistant."
    },
    {
      "role": "user", 
      "content": "Hello, how are you?"
    }
  ],
  "temperature": 0.7,
  "top_p": 1.0,
  "max_tokens": 150,
  "max_completion_tokens": 150,
  "stream": false
}
```

#### Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `model` | string | Yes | - | ID model yang akan digunakan |
| `messages` | array | Yes | - | List pesan dalam format chat |
| `temperature` | number | No | 0.7 | Mengontrol randomness (0.0-2.0) |
| `top_p` | number | No | 1.0 | Nucleus sampling threshold (0.0-1.0) |
| `max_tokens` | integer | No | 4096 | Maximum tokens untuk completion |
| `max_completion_tokens` | integer | No | - | Alias untuk max_tokens |
| `stream` | boolean | No | false | Enable streaming response |

#### Message Format

```json
{
  "role": "system|user|assistant|developer",
  "content": "Message content"
}
```

**Role Types:**
- `system`: System instructions/prompts
- `user`: User input
- `assistant`: Assistant responses  
- `developer`: Developer messages (untuk fine-tuning)

#### Response (Non-streaming)

```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion",
  "created": 1677652288,
  "model": "onnx-model",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Hello! I'm doing well, thank you for asking. How can I help you today?"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 13,
    "completion_tokens": 17,
    "total_tokens": 30
  }
}
```

#### Response (Streaming)

Streaming menggunakan Server-Sent Events (SSE) format:

```
data: {"id":"chatcmpl-abc123","object":"chat.completion.chunk","created":1677652288,"model":"onnx-model","choices":[{"index":0,"delta":{"content":"Hello"},"finish_reason":null}]}

data: {"id":"chatcmpl-abc123","object":"chat.completion.chunk","created":1677652288,"model":"onnx-model","choices":[{"index":0,"delta":{"content":"!"},"finish_reason":null}]}

data: {"id":"chatcmpl-abc123","object":"chat.completion.chunk","created":1677652288,"model":"onnx-model","choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}

data: [DONE]
```

#### cURL Example

```bash
# Non-streaming
curl -X POST "http://localhost:8000/chat/completions" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "onnx-model",
    "messages": [
      {"role": "user", "content": "Write a haiku about programming"}
    ],
    "temperature": 0.8,
    "max_tokens": 100
  }'

# Streaming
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

---

### 2. Text Completions

**Endpoint:** `POST /completions`  
**Kompatibilitas:** OpenAI Completions API (Legacy)  
**Deskripsi:** Membuat completion untuk prompt yang diberikan.

#### Request Body

```json
{
  "model": "onnx-model",
  "prompt": "The future of artificial intelligence is",
  "temperature": 0.7,
  "top_p": 1.0,
  "max_tokens": 150,
  "stream": false
}
```

#### Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `model` | string | Yes | - | ID model yang akan digunakan |
| `prompt` | string/array | Yes | - | Text prompt atau array of prompts |
| `temperature` | number | No | 0.7 | Mengontrol randomness (0.0-2.0) |
| `top_p` | number | No | 1.0 | Nucleus sampling threshold (0.0-1.0) |
| `max_tokens` | integer | No | 4096 | Maximum tokens untuk completion |

#### Response

```json
{
  "id": "cmpl-abc123",
  "object": "text_completion", 
  "created": 1677652288,
  "model": "onnx-model",
  "choices": [
    {
      "text": "bright and full of possibilities. Machine learning continues to advance...",
      "index": 0,
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 8,
    "completion_tokens": 15,
    "total_tokens": 23
  }
}
```

#### cURL Example

```bash
curl -X POST "http://localhost:8000/completions" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "onnx-model",
    "prompt": "Python is a programming language that",
    "max_tokens": 50,
    "temperature": 0.5
  }'
```

---

### 3. Response Generation

**Endpoint:** `POST /responses`  
**Kompatibilitas:** New OpenAI Response API  
**Deskripsi:** Membuat response menggunakan endpoint OpenAI yang baru.

#### Request Body

```json
{
  "model": "onnx-model",
  "input": "Explain quantum computing in simple terms"
}
```

#### Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `model` | string | Yes | - | ID model yang akan digunakan |
| `input` | string | Yes | - | Input text untuk generate response |

#### Response

```json
{
  "id": "resp-abc123",
  "object": "response",
  "created": 1677652288,
  "model": "onnx-model",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Quantum computing is a revolutionary computing paradigm..."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 8,
    "completion_tokens": 45,
    "total_tokens": 53
  }
}
```

---

## Model Management

### 4. List Models

**Endpoint:** `GET /models`  
**Kompatibilitas:** OpenAI Models API  
**Deskripsi:** Menampilkan list model yang tersedia.

#### Response

```json
{
  "object": "list",
  "data": [
    {
      "id": "onnx-model",
      "object": "model",
      "created": 1677652288,
      "owned_by": "onnx-inference"
    }
  ]
}
```

#### cURL Example

```bash
curl -X GET "http://localhost:8000/models"
```

---

### 5. Get Model Details

**Endpoint:** `GET /models/{model_id}`  
**Kompatibilitas:** OpenAI Models API dengan extensions  
**Deskripsi:** Menampilkan detail model dan parameter yang tersedia.

#### Path Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `model_id` | string | Yes | ID model (contoh: "onnx-model") |

#### Response

```json
{
  "id": "onnx-model",
  "object": "model",
  "created": 1677652288,
  "owned_by": "onnx-inference",
  "permission": [],
  "root": null,
  "parent": null,
  "parameters": {
    "defaults": {
      "temperature": 0.7,
      "top_p": 1.0,
      "max_tokens": 4096
    },
    "parameter_info": {
      "temperature": {
        "range": [0.0, 2.0],
        "description": "Controls randomness in output. Lower values (0.0-0.3) are deterministic, higher values (1.0-2.0) are more creative.",
        "recommendations": {
          "factual_tasks": 0.0,
          "balanced_responses": 0.7,
          "creative_writing": 1.2
        }
      },
      "top_p": {
        "range": [0.0, 1.0],
        "description": "Nucleus sampling threshold. Controls diversity by considering only tokens with cumulative probability up to top_p.",
        "recommendations": {
          "focused_responses": 0.5,
          "balanced_diversity": 0.9,
          "high_diversity": 0.95
        }
      },
      "max_tokens": {
        "range": [1, 4096],
        "description": "Maximum number of tokens to generate in the completion."
      }
    },
    "openai_compatibility": {
      "supported_parameters": ["temperature", "top_p", "max_tokens", "max_completion_tokens"],
      "fallback_behavior": "Uses environment defaults when parameters not specified in requests"
    }
  }
}
```

#### cURL Example

```bash
curl -X GET "http://localhost:8000/models/onnx-model"
```

---

## Health & Monitoring Endpoints

### 6. API Root

**Endpoint:** `GET /`  
**Deskripsi:** Menampilkan informasi dasar API dan status sistem.

#### Response

```json
{
  "name": "ONNX Inference API",
  "version": "1.0.0", 
  "status": "running",
  "model_ready": true,
  "cache_connected": true,
  "device_info": {
    "best_provider": "CPUExecutionProvider",
    "available_providers": ["CPUExecutionProvider", "CoreMLExecutionProvider"]
  },
  "docs": "/docs",
  "health_check": "/health",
  "ready_check": "/ready",
  "metrics": "disabled"
}
```

---

### 7. Health Check

**Endpoint:** `GET /health`  
**Deskripsi:** Health check lengkap untuk semua dependencies.

#### Response (Healthy)

```json
{
  "status": "healthy",
  "model_status": {
    "status": "healthy",
    "model_loaded": true,
    "provider": "CPUExecutionProvider"
  },
  "cache_status": {
    "status": "healthy", 
    "connected": true,
    "latency_ms": 1.2
  },
  "system_info": {
    "best_provider": "CPUExecutionProvider",
    "available_providers": ["CPUExecutionProvider", "CoreMLExecutionProvider"]
  }
}
```

#### Response (Unhealthy)

```json
{
  "status": "unhealthy",
  "model_status": {
    "status": "unhealthy",
    "error": "Model file not found"
  },
  "cache_status": {
    "status": "disconnected",
    "error": "Connection refused"
  },
  "system_info": {
    "best_provider": "CPUExecutionProvider",
    "available_providers": ["CPUExecutionProvider"]
  }
}
```

**Status Codes:**
- `200`: Service healthy
- `503`: Service unhealthy

---

### 8. Readiness Check

**Endpoint:** `GET /ready`  
**Deskripsi:** Readiness probe untuk container orchestration (Kubernetes, Docker Swarm).

#### Response (Ready)

```json
{
  "status": "ready",
  "timestamp": 1677652288
}
```

#### Response (Not Ready)

```json
{
  "error": {
    "message": "Service not ready",
    "type": "service_unavailable",
    "code": "service_unavailable"
  }
}
```

**Status Codes:**
- `200`: Service ready
- `503`: Service not ready

---

### 9. Ping

**Endpoint:** `GET /ping`  
**Deskripsi:** Simple connectivity test.

#### Response

```json
{
  "status": "pong",
  "timestamp": 1677652288
}
```

---

### 10. Cache Metrics

**Endpoint:** `GET /metrics/cache`  
**Deskripsi:** Statistik cache dan performance metrics.

#### Response

```json
{
  "cache_statistics": {
    "is_llm_model": true,
    "supports_kv_cache": true,
    "max_cache_size_mb": 128,
    "cache_utilization": 0.35,
    "hit_rate": 0.85,
    "cache_hits": 1250,
    "cache_misses": 221
  },
  "model_info": {
    "is_llm_model": true,
    "supports_kv_cache": true,
    "max_cache_size_mb": 128,
    "current_cache_utilization": "35.00%"
  },
  "performance": {
    "cache_hit_rate": "85.00%",
    "total_cache_hits": 1250,
    "total_cache_misses": 221
  },
  "timestamp": 1677652288
}
```

---

## Error Handling

API menggunakan HTTP status codes standar dan mengembalikan error dalam format OpenAI-compatible.

### Error Response Format

```json
{
  "error": {
    "message": "Description of the error",
    "type": "error_type",
    "code": "error_code"
  }
}
```

### Common Error Codes

| Status Code | Error Type | Description |
|-------------|------------|-------------|
| `400` | `invalid_request_error` | Request tidak valid (parameter salah, dll) |
| `404` | `not_found_error` | Resource tidak ditemukan (model, endpoint) |
| `429` | `rate_limit_exceeded` | Rate limit terlampaui |
| `500` | `internal_error` | Server error internal |
| `503` | `service_unavailable` | Service tidak tersedia (startup, maintenance) |

### Error Examples

#### Invalid Request (400)

```json
{
  "error": {
    "message": "Missing required parameter: 'messages'",
    "type": "invalid_request_error",
    "code": "missing_parameter"
  }
}
```

#### Rate Limit Exceeded (429)

```json
{
  "error": {
    "message": "Rate limit exceeded: 60 requests per minute",
    "type": "rate_limit_exceeded",
    "code": "rate_limit_exceeded"
  }
}
```

#### Model Not Found (404)

```json
{
  "error": {
    "message": "Model not found",
    "type": "not_found_error", 
    "code": "model_not_found"
  }
}
```

#### Internal Server Error (500)

```json
{
  "error": {
    "message": "Internal server error",
    "type": "internal_error",
    "code": "internal_error"
  }
}
```

---

## Rate Limiting

API menggunakan rate limiting berbasis IP address dengan multiple time windows:

- **Per Minute**: 60 requests
- **Per Hour**: 1000 requests  
- **Per Day**: 10000 requests
- **Burst**: 10 requests

Rate limit headers disertakan dalam response:

```
X-RateLimit-Limit-minute: 60
X-RateLimit-Remaining-minute: 59
X-RateLimit-Reset-minute: 1677652348
X-RateLimit-Limit-hour: 1000
X-RateLimit-Remaining-hour: 999
X-RateLimit-Reset-hour: 1677655888
```

---

## Parameter Recommendations

### Temperature Guidelines

| Use Case | Recommended Temperature | Description |
|----------|------------------------|-------------|
| **Factual Q&A** | 0.0 - 0.3 | Deterministic, factual responses |
| **Code Generation** | 0.0 - 0.2 | Precise, syntactically correct code |
| **Conversational AI** | 0.7 - 0.9 | Balanced natural responses |
| **Creative Writing** | 1.0 - 1.5 | More varied, creative outputs |
| **Brainstorming** | 1.2 - 2.0 | Highly creative, diverse ideas |

### Top-P Guidelines

| Use Case | Recommended Top-P | Description |
|----------|------------------|-------------|
| **Focused Responses** | 0.1 - 0.5 | Narrow token selection |
| **Balanced Diversity** | 0.8 - 0.95 | Good balance of coherence and variety |
| **High Diversity** | 0.95 - 1.0 | Maximum token diversity |

### Max Tokens Guidelines

| Response Type | Recommended Max Tokens |
|---------------|----------------------|
| **Short Answers** | 50 - 150 |
| **Explanations** | 200 - 500 |
| **Long-form Content** | 500 - 2000 |
| **Maximum Context** | Up to 4096 |

---

## Performance Tips

1. **Use Caching**: Identical requests akan di-cache otomatis
2. **Optimize Temperature**: Lower temperature = faster inference
3. **Limit Max Tokens**: Set max_tokens sesuai kebutuhan untuk response time optimal  
4. **Streaming**: Gunakan streaming untuk UI responsif
5. **Batch Processing**: Group multiple requests jika memungkinkan

---

## OpenAI Client Library Examples

### Python

```python
import openai

# Initialize client
client = openai.OpenAI(
    base_url="http://localhost:8000",
    api_key="not-required"
)

# Chat completion
response = client.chat.completions.create(
    model="onnx-model",
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "What is machine learning?"}
    ],
    temperature=0.7,
    max_tokens=200
)

print(response.choices[0].message.content)

# Streaming chat completion
stream = client.chat.completions.create(
    model="onnx-model",
    messages=[{"role": "user", "content": "Tell me a story"}],
    stream=True,
    temperature=1.0
)

for chunk in stream:
    if chunk.choices[0].delta.content is not None:
        print(chunk.choices[0].delta.content, end="")
```

### Node.js

```javascript
import OpenAI from 'openai';

// Initialize client
const openai = new OpenAI({
  baseURL: 'http://localhost:8000',
  apiKey: 'not-required'
});

// Chat completion
const response = await openai.chat.completions.create({
  model: 'onnx-model',
  messages: [
    { role: 'system', content: 'You are a helpful assistant.' },
    { role: 'user', content: 'What is machine learning?' }
  ],
  temperature: 0.7,
  max_tokens: 200
});

console.log(response.choices[0].message.content);

// Streaming chat completion
const stream = await openai.chat.completions.create({
  model: 'onnx-model',
  messages: [{ role: 'user', content: 'Tell me a story' }],
  stream: true,
  temperature: 1.0
});

for await (const chunk of stream) {
  const content = chunk.choices[0]?.delta?.content;
  if (content) {
    process.stdout.write(content);
  }
}
```

---

Untuk informasi lebih lanjut, lihat [dokumentasi interaktif](http://localhost:8000/docs) ketika server berjalan.