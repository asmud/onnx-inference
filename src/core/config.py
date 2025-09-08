from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
import os


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False,
        protected_namespaces=('settings_',)
    )
    # API Configuration
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    api_workers: int = Field(default=4, env="API_WORKERS")
    api_reload: bool = Field(default=False, env="API_RELOAD")
# api_log_level now derived from log_level
    
    # Model Configuration
    model_path: str = Field(default="/models/model.onnx", env="MODEL_PATH")
    model_device: str = Field(default="auto", env="MODEL_DEVICE")
    model_providers: str = Field(
        default="CPUExecutionProvider,CUDAExecutionProvider,CoreMLExecutionProvider",
        env="MODEL_PROVIDERS"
    )
    model_cache_size: int = Field(default=128, env="MODEL_CACHE_SIZE")
    model_max_batch_size: int = Field(default=32, env="MODEL_MAX_BATCH_SIZE")
    model_timeout: int = Field(default=30, env="MODEL_TIMEOUT")
    
    # OpenAI API Compatibility
    default_model_name: str = Field(default="onnx-model", env="DEFAULT_MODEL_NAME")
    max_tokens: int = Field(default=4096, env="MAX_TOKENS")
    default_temperature: float = Field(default=0.7, env="DEFAULT_TEMPERATURE")
    default_top_p: float = Field(default=1.0, env="DEFAULT_TOP_P")
    
    # Redis Configuration
    redis_host: str = Field(default="localhost", env="REDIS_HOST")
    redis_port: int = Field(default=6379, env="REDIS_PORT")
    redis_db: int = Field(default=0, env="REDIS_DB")
    redis_password: Optional[str] = Field(default=None, env="REDIS_PASSWORD")
    redis_ssl: bool = Field(default=False, env="REDIS_SSL")
    redis_timeout: float = Field(default=5.0, env="REDIS_TIMEOUT")
    redis_cache_ttl: int = Field(default=3600, env="REDIS_CACHE_TTL")
    redis_max_connections: int = Field(default=10, env="REDIS_MAX_CONNECTIONS")
    
    # Rate Limiting
    rate_limit_enabled: bool = Field(default=True, env="RATE_LIMIT_ENABLED")
    rate_limit_requests_per_minute: int = Field(default=60, env="RATE_LIMIT_REQUESTS_PER_MINUTE")
    rate_limit_requests_per_hour: int = Field(default=1000, env="RATE_LIMIT_REQUESTS_PER_HOUR")
    rate_limit_requests_per_day: int = Field(default=10000, env="RATE_LIMIT_REQUESTS_PER_DAY")
    rate_limit_burst_size: int = Field(default=10, env="RATE_LIMIT_BURST_SIZE")
    
    # Monitoring & Metrics - Prometheus removed
    
    # Logging (Unified)
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = Field(default="json", env="LOG_FORMAT") 
    log_file: Optional[str] = Field(default=None, env="LOG_FILE")
    
    @property
    def api_log_level(self) -> str:
        """Derive uvicorn log level from main log level."""
        return self.log_level.lower()
    
    @property
    def access_log_enabled(self) -> bool:
        """Enable access logs for DEBUG and INFO levels."""
        return self.log_level.upper() in ["DEBUG", "INFO"]
    
    # Security (IP-based only)
    cors_enabled: bool = Field(default=True, env="CORS_ENABLED")
    cors_origins: str = Field(default="*", env="CORS_ORIGINS")
    trusted_ips: str = Field(default="127.0.0.1,::1", env="TRUSTED_IPS")
    
    def get_cors_origins_list(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        if self.cors_origins:
            return [origin.strip() for origin in self.cors_origins.split(",")]
        return ["*"]
    
    def get_trusted_ips_list(self) -> List[str]:
        """Parse trusted IPs from comma-separated string."""
        if self.trusted_ips:
            return [ip.strip() for ip in self.trusted_ips.split(",")]
        return ["127.0.0.1", "::1"]
    
    # Performance
    async_pool_size: int = Field(default=100, env="ASYNC_POOL_SIZE")
    max_concurrent_requests: int = Field(default=50, env="MAX_CONCURRENT_REQUESTS")
    request_timeout: int = Field(default=60, env="REQUEST_TIMEOUT")
    keepalive_timeout: int = Field(default=5, env="KEEPALIVE_TIMEOUT")
    
    # Health Check
    health_check_endpoint: str = Field(default="/health", env="HEALTH_CHECK_ENDPOINT")
    health_check_enabled: bool = Field(default=True, env="HEALTH_CHECK_ENABLED")
    ready_check_endpoint: str = Field(default="/ready", env="READY_CHECK_ENDPOINT")
    
    # Development  
    profile_enabled: bool = Field(default=False, env="PROFILE_ENABLED")
    
    @property
    def debug(self) -> bool:
        """Enable debug mode for DEBUG log level."""
        return self.log_level.upper() == "DEBUG"
    
    @property
    def model_providers_list(self) -> List[str]:
        return [p.strip() for p in self.model_providers.split(",") if p.strip()]
    
    @property
    def redis_url(self) -> str:
        scheme = "rediss" if self.redis_ssl else "redis"
        auth = f":{self.redis_password}@" if self.redis_password else ""
        return f"{scheme}://{auth}{self.redis_host}:{self.redis_port}/{self.redis_db}"
    


# Global settings instance
settings = Settings()