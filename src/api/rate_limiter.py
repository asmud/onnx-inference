import asyncio
import time
from typing import Dict, Optional, Tuple
import logging
from collections import defaultdict, deque

from fastapi import HTTPException, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from ..core.config import settings
from ..core.redis_cache import redis_cache

logger = logging.getLogger(__name__)


class AdvancedRateLimiter:
    def __init__(self):
        self.enabled = settings.rate_limit_enabled
        self.requests_per_minute = settings.rate_limit_requests_per_minute
        self.requests_per_hour = settings.rate_limit_requests_per_hour
        self.requests_per_day = settings.rate_limit_requests_per_day
        self.burst_size = settings.rate_limit_burst_size
        
        # In-memory fallback storage (used when Redis is unavailable)
        self._memory_store: Dict[str, Dict[str, deque]] = defaultdict(lambda: {
            "minute": deque(),
            "hour": deque(),
            "day": deque()
        })
        
        # Rate limit windows in seconds
        self._windows = {
            "minute": 60,
            "hour": 3600,
            "day": 86400
        }
        
        # Rate limit thresholds
        self._limits = {
            "minute": self.requests_per_minute,
            "hour": self.requests_per_hour,
            "day": self.requests_per_day
        }
    
    def get_client_identifier(self, request: Request) -> str:
        """Get client identifier for rate limiting (IP-based only)."""
        client_ip = get_remote_address(request)
        
        # Check if IP is in trusted list
        if client_ip in settings.get_trusted_ips_list():
            return f"trusted:{client_ip}"
        
        return f"ip:{client_ip}"
    
    async def _get_redis_key(self, identifier: str, window: str) -> str:
        """Generate Redis key for rate limiting."""
        return f"rate_limit:{identifier}:{window}"
    
    async def _check_redis_rate_limit(
        self, 
        identifier: str, 
        window: str, 
        limit: int
    ) -> Tuple[bool, int, int]:
        """Check rate limit using Redis."""
        if not redis_cache.is_connected:
            return await self._check_memory_rate_limit(identifier, window, limit)
        
        try:
            current_time = int(time.time())
            window_start = current_time - self._windows[window]
            
            redis_key = await self._get_redis_key(identifier, window)
            
            # Use Redis pipeline for atomic operations
            pipe = redis_cache.redis.pipeline()
            
            # Remove expired entries
            pipe.zremrangebyscore(redis_key, 0, window_start)
            
            # Count current requests in window
            pipe.zcard(redis_key)
            
            # Add current request
            pipe.zadd(redis_key, {str(current_time): current_time})
            
            # Set expiration
            pipe.expire(redis_key, self._windows[window])
            
            results = await pipe.execute()
            current_count = results[1]
            
            # Check if limit exceeded (before adding current request)
            is_allowed = current_count < limit
            remaining = max(0, limit - current_count - (1 if is_allowed else 0))
            
            if not is_allowed:
                # Remove the request we just added since it's not allowed
                await redis_cache.redis.zrem(redis_key, str(current_time))
            
            return is_allowed, remaining, current_count + (1 if is_allowed else 0)
            
        except Exception as e:
            logger.warning(f"Redis rate limiting failed, using memory fallback: {e}")
            return await self._check_memory_rate_limit(identifier, window, limit)
    
    async def _check_memory_rate_limit(
        self, 
        identifier: str, 
        window: str, 
        limit: int
    ) -> Tuple[bool, int, int]:
        """Check rate limit using in-memory storage."""
        current_time = time.time()
        window_start = current_time - self._windows[window]
        
        # Get or create deque for this identifier and window
        request_times = self._memory_store[identifier][window]
        
        # Remove expired entries
        while request_times and request_times[0] < window_start:
            request_times.popleft()
        
        current_count = len(request_times)
        is_allowed = current_count < limit
        
        if is_allowed:
            request_times.append(current_time)
            current_count += 1
        
        remaining = max(0, limit - current_count)
        
        return is_allowed, remaining, current_count
    
    async def check_rate_limit(self, request: Request) -> Tuple[bool, Dict[str, any]]:
        """Check if request is within rate limits."""
        if not self.enabled:
            return True, {}
        
        identifier = self.get_client_identifier(request)
        
        # Skip rate limiting for trusted IPs
        if identifier.startswith("trusted:"):
            return True, {"trusted": True}
        
        # Check all rate limit windows
        rate_limit_info = {}
        overall_allowed = True
        
        for window, limit in self._limits.items():
            is_allowed, remaining, current_count = await self._check_redis_rate_limit(
                identifier, window, limit
            )
            
            rate_limit_info[window] = {
                "limit": limit,
                "remaining": remaining,
                "current": current_count,
                "reset_time": int(time.time() + self._windows[window])
            }
            
            if not is_allowed:
                overall_allowed = False
                rate_limit_info["exceeded_window"] = window
                break
        
        return overall_allowed, rate_limit_info
    
    def get_rate_limit_headers(self, rate_limit_info: Dict[str, any]) -> Dict[str, str]:
        """Generate rate limit headers for response."""
        if not rate_limit_info or rate_limit_info.get("trusted"):
            return {}
        
        headers = {}
        
        # Use minute window for primary headers (most restrictive)
        minute_info = rate_limit_info.get("minute", {})
        if minute_info:
            headers.update({
                "X-RateLimit-Limit": str(minute_info["limit"]),
                "X-RateLimit-Remaining": str(minute_info["remaining"]),
                "X-RateLimit-Reset": str(minute_info["reset_time"]),
            })
        
        # Add additional window information
        for window in ["hour", "day"]:
            if window in rate_limit_info:
                info = rate_limit_info[window]
                headers[f"X-RateLimit-Limit-{window.title()}"] = str(info["limit"])
                headers[f"X-RateLimit-Remaining-{window.title()}"] = str(info["remaining"])
        
        return headers


# Create global rate limiter instance
advanced_rate_limiter = AdvancedRateLimiter()

# Create slowapi limiter for basic rate limiting
def get_client_id(request: Request):
    return advanced_rate_limiter.get_client_identifier(request)

limiter = Limiter(
    key_func=get_client_id,
    storage_uri=settings.redis_url if settings.rate_limit_enabled else "memory://",
    default_limits=[f"{settings.rate_limit_requests_per_minute}/minute"]
)


async def rate_limit_middleware(request: Request, call_next):
    """Advanced rate limiting middleware."""
    if not settings.rate_limit_enabled:
        response = await call_next(request)
        return response
    
    # Check rate limits
    is_allowed, rate_limit_info = await advanced_rate_limiter.check_rate_limit(request)
    
    if not is_allowed:
        exceeded_window = rate_limit_info.get("exceeded_window", "minute")
        window_info = rate_limit_info[exceeded_window]
        
        # Create rate limit exceeded response
        headers = advanced_rate_limiter.get_rate_limit_headers(rate_limit_info)
        
        raise HTTPException(
            status_code=429,
            detail={
                "error": {
                    "message": f"Rate limit exceeded for {exceeded_window} window",
                    "type": "rate_limit_exceeded",
                    "code": "rate_limit_exceeded",
                    "limit": window_info["limit"],
                    "remaining": window_info["remaining"],
                    "reset_time": window_info["reset_time"]
                }
            },
            headers=headers
        )
    
    # Process request
    response = await call_next(request)
    
    # Add rate limit headers to response
    headers = advanced_rate_limiter.get_rate_limit_headers(rate_limit_info)
    for key, value in headers.items():
        response.headers[key] = value
    
    return response


# Exception handler for SlowAPI rate limits (fallback)
async def custom_rate_limit_handler(request: Request, exc: RateLimitExceeded):
    """Custom rate limit exceeded handler."""
    response_data = {
        "error": {
            "message": "Rate limit exceeded",
            "type": "rate_limit_exceeded", 
            "code": "rate_limit_exceeded"
        }
    }
    
    return HTTPException(
        status_code=429,
        detail=response_data
    )