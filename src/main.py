import logging
import sys
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi
import uvicorn

# Local imports
from .core.config import settings
from .core.inference_engine import inference_engine
from .core.redis_cache import redis_cache
from .api.routes import router
from .api.rate_limiter import rate_limit_middleware, limiter
# Metrics completely removed
from .utils.device_detector import get_device_detector

# Configure logging
log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s" if settings.log_format != "json" else "%(message)s"
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format=log_format,
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(settings.log_file) if settings.log_file else logging.NullHandler()
    ]
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan context manager."""
    # Startup
    logger.info("Starting ONNX Inference API...")
    
    startup_start = time.time()
    
    try:
        # Initialize components
        logger.info("Initializing device detection...")
        device_info = get_device_detector().get_device_info()
        logger.info(f"Device info: {device_info}")
        
        # Connect to Redis
        logger.info("Connecting to Redis cache...")
        await redis_cache.connect()
        
        # Initialize ONNX model
        logger.info("Loading ONNX model...")
        await inference_engine.initialize()
        
        # Metrics removed
        
        startup_time = time.time() - startup_start
        logger.info(f"ONNX Inference API started successfully in {startup_time:.2f}s")
        
    except Exception as e:
        logger.error(f"Failed to start ONNX Inference API: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down ONNX Inference API...")
    
    # Cleanup tasks
    await inference_engine.shutdown()
    await redis_cache.disconnect()
    
    logger.info("ONNX Inference API shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="ONNX Inference API",
    description="""
## High-Performance OpenAI-Compatible ONNX Inference API

This API provides OpenAI-compatible endpoints for ONNX model inference with:

- **🚀 High Performance**: Optimized ONNX Runtime with device detection (CPU, CUDA, CoreML)
- **🔌 OpenAI Compatible**: Drop-in replacement for OpenAI API clients
- **⚡ Async First**: Built on FastAPI with async/await support
- **🗄️ Redis Caching**: Intelligent caching for improved performance
- **🛡️ Rate Limiting**: Configurable rate limiting with multiple time windows
- **📊 Monitoring**: Prometheus metrics and health checks
- **🔧 Configurable**: Environment-based configuration

### Available Endpoints:

- **Chat Completions**: `/chat/completions` (with streaming support)
- **Text Completions**: `/completions`
- **Response Generation**: `/responses` (new OpenAI endpoint)
- **Model Management**: `/models`
- **Health Checks**: `/health`, `/ready`
- **Metrics**: `/metrics` (Prometheus format)

### Access Control:
- IP-based access control and rate limiting
- Configurable trusted IP addresses
- No authentication required

### Performance:
- Automatic device detection and optimization
- Redis caching for repeated requests
- Concurrent request handling
- Memory-efficient batch processing
    """,
    version="1.0.0",
    contact={
        "name": "ONNX Inference API",
        "url": "https://github.com/your-org/onnx-inference-api",
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT",
    },
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# Add middleware
if settings.cors_enabled:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_cors_origins_list(),
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

# Add trusted host middleware if not in debug mode
if not settings.debug:
    app.add_middleware(
        TrustedHostMiddleware, 
        allowed_hosts=["localhost", "127.0.0.1", "*"] if settings.debug else ["localhost"]
    )

# Add rate limiting middleware
app.middleware("http")(rate_limit_middleware)

# Prometheus metrics completely removed

# Add routes
#app.include_router(router, prefix="/v1")

# Add routes without version prefix for compatibility
app.include_router(router)

# Custom OpenAPI schema modifications
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes
    )
    
    # No authentication required - IP-based access only
    
    # Add custom info
    openapi_schema["info"]["x-logo"] = {
        "url": "https://onnx.ai/onnx/img/ONNX-Logo.png"
    }
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

# Custom OpenAPI schema applied

app.openapi = custom_openapi

# Add rate limiter state
app.state.limiter = limiter

# Custom exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom HTTP exception handler."""
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.detail if isinstance(exc.detail, dict) else {"error": {"message": str(exc.detail)}}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """General exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "message": "Internal server error",
                "type": "internal_error",
                "code": "internal_error"
            }
        }
    )


# Middleware for request logging and metrics
@app.middleware("http")
async def request_middleware(request: Request, call_next):
    """Request middleware for logging and metrics."""
    start_time = time.time()
    
    # Process request
    try:
        response = await call_next(request)
        
        # Calculate duration
        duration = time.time() - start_time
        
        # Log request
        if settings.access_log_enabled:
            logger.info(
                f"{request.client.host if request.client else 'unknown'} "
                f"{request.method} {request.url.path} "
                f"{response.status_code} {duration:.3f}s"
            )
        
        # Metrics removed
        
        # Add performance headers
        response.headers["X-Response-Time"] = f"{duration:.3f}s"
        response.headers["X-API-Version"] = "1.0.0"
        
        return response
        
    except Exception as e:
        duration = time.time() - start_time
        
        # Log error
        logger.error(f"Request failed: {request.method} {request.url.path} - {e}")
        
        # Error metrics removed
        
        raise


# Root endpoint
@app.get(
    "/",
    summary="API Root",
    description="""Returns basic API information and status.""",
    tags=["Health & Monitoring"],
    responses={
        200: {"description": "API information"}
    }
)
async def root():
    """Root endpoint with API information."""
    return {
        "name": "ONNX Inference API",
        "version": "1.0.0",
        "status": "running",
        "model_ready": inference_engine.is_ready,
        "cache_connected": redis_cache.is_connected,
        "device_info": get_device_detector().get_device_info(),
        "docs": "/docs" if settings.debug else "disabled",
        "health_check": settings.health_check_endpoint if settings.health_check_enabled else "disabled",
        "ready_check": settings.ready_check_endpoint,
        "metrics": "disabled"
    }


# Additional health endpoint at root level
@app.get(
    "/ping",
    summary="Ping endpoint",
    description="""Simple ping endpoint for basic connectivity testing.""",
    tags=["Health & Monitoring"],
    responses={
        200: {"description": "Pong response"}
    }
)
async def ping():
    """Simple ping endpoint."""
    return {"status": "pong", "timestamp": int(time.time())}


def create_app() -> FastAPI:
    """Factory function to create FastAPI app."""
    return app


def run_server():
    """Run the server with uvicorn."""
    uvicorn_config = {
        "app": "src.main:app",
        "host": settings.api_host,
        "port": settings.api_port,
        "workers": 1,  # Use 1 worker with async for better resource sharing
        "loop": "asyncio",
        "http": "httptools",
        "access_log": settings.access_log_enabled,
        "log_level": settings.api_log_level,
        "reload": settings.api_reload and settings.debug,
        "timeout_keep_alive": settings.keepalive_timeout,
        "limit_max_requests": 1000,  # Restart worker after 1000 requests to prevent memory leaks
        "backlog": 2048,
    }
    
    logger.info(f"Starting server on {settings.api_host}:{settings.api_port}")
    logger.info(f"Configuration: {uvicorn_config}")
    
    uvicorn.run(**uvicorn_config)


if __name__ == "__main__":
    run_server()