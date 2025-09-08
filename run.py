#!/usr/bin/env python3
"""
ONNX Inference API Runner
Provides both development and production-ready configurations
"""

import multiprocessing
import os
import sys
from pathlib import Path

import uvicorn
from gunicorn.app.base import BaseApplication

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.core.config import settings


class GunicornApp(BaseApplication):
    """Custom Gunicorn application for deployment."""
    
    def __init__(self, app_module, options=None):
        self.options = options or {}
        self.app_module = app_module
        super().__init__()
    
    def load_config(self):
        """Load Gunicorn configuration."""
        config = {key: value for key, value in self.options.items()
                  if key in self.cfg.settings and value is not None}
        for key, value in config.items():
            self.cfg.set(key.lower(), value)
    
    def load(self):
        """Load the application module."""
        return self.app_module


def get_optimal_worker_count():
    """Calculate optimal number of workers based on CPU cores."""
    cpu_count = multiprocessing.cpu_count()
    
    # For CPU-intensive inference tasks, use fewer workers
    # For I/O-bound tasks, you might use more
    if cpu_count <= 2:
        return 1
    elif cpu_count <= 4:
        return 2
    else:
        return min(cpu_count // 2, 8)  # Cap at 8 workers


def run_with_uvicorn():
    """Run with optimized uvicorn (single worker, high concurrency)."""
    print("Starting ONNX Inference API with Uvicorn...")
    print(f"Host: {settings.api_host}:{settings.api_port}")
    print(f"Workers: 1 (async mode)")
    print(f"Device: {settings.model_device}")
    print(f"Model: {settings.model_path}")
    
    uvicorn.run(
        "src.main:app",
        host=settings.api_host,
        port=settings.api_port,
        workers=1,  # Single worker with async for better resource sharing
        
        # Performance optimizations
        loop="asyncio",
        http="httptools",
        lifespan="on",
        
        # Connection handling
        timeout_keep_alive=settings.keepalive_timeout,
        timeout_graceful_shutdown=30,
        backlog=2048,
        limit_max_requests=1000,
        limit_concurrency=settings.max_concurrent_requests,
        
        # Logging
        access_log=settings.access_log_enabled,
        log_level=settings.api_log_level.lower(),
        use_colors=not settings.log_format == "json",
        
        # Development vs Production
        reload=settings.api_reload and settings.debug,
        reload_dirs=["src"] if settings.debug else None,
        
        # SSL (if certificates are provided)
        ssl_keyfile=os.getenv("SSL_KEYFILE"),
        ssl_certfile=os.getenv("SSL_CERTFILE"),
        
        # Headers
        server_header=False,  # Don't expose server info
        date_header=True,
    )


def run_with_gunicorn():
    """Run with Gunicorn for multi-worker deployment."""
    # Use configured workers or calculate optimal count
    worker_count = settings.api_workers if settings.api_workers > 0 else get_optimal_worker_count()
    
    print("Starting ONNX Inference API with Gunicorn...")
    print(f"Host: {settings.api_host}:{settings.api_port}")
    worker_source = "configured" if settings.api_workers > 0 else "auto-calculated"
    print(f"Workers: {worker_count} ({worker_source})")
    print(f"Device: {settings.model_device}")
    print(f"Model: {settings.model_path}")
    
    # Import the app
    from src.main import app
    
    options = {
        # Basic configuration
        'bind': f'{settings.api_host}:{settings.api_port}',
        'workers': worker_count,
        'worker_class': 'uvicorn.workers.UvicornWorker',
        
        # Performance tuning
        'worker_connections': 1000,
        'max_requests': 1000,
        'max_requests_jitter': 100,
        'preload_app': True,  # Important for ONNX model sharing
        'timeout': settings.request_timeout,
        'keepalive': settings.keepalive_timeout,
        
        # Memory management
        'max_worker_memory_usage': 1024 * 1024 * 1024,  # 1GB per worker
        
        # Logging
        'access_log_format': '%(h)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s',
        'accesslog': '-' if settings.access_log_enabled else None,
        'errorlog': '-',
        'loglevel': settings.api_log_level.lower(),
        'capture_output': True,
        
        # Process management
        'pidfile': '/tmp/onnx-inference.pid',
        'daemon': False,
        'user': None,
        'group': None,
        'tmp_upload_dir': None,
        
        # Security
        'limit_request_line': 4096,
        'limit_request_fields': 100,
        'limit_request_field_size': 8190,
    }
    
    GunicornApp(app, options).run()


def main():
    """Main runner entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Run ONNX Inference API')
    parser.add_argument(
        '--server',
        choices=['uvicorn', 'gunicorn'],
        default='uvicorn',
        help='Server to use (default: uvicorn)'
    )
    parser.add_argument(
        '--production',
        action='store_true',
        help='Run in production mode with multiple workers'
    )
    parser.add_argument(
        '--dev',
        action='store_true',
        help='Run in development mode with auto-reload'
    )
    
    args = parser.parse_args()
    
    # Override settings based on arguments
    if args.dev:
        settings.api_reload = True
        settings.log_level = "DEBUG"
    
    if args.production or args.server == 'gunicorn':
        settings.api_reload = False
        run_with_gunicorn()
    else:
        run_with_uvicorn()


if __name__ == "__main__":
    main()