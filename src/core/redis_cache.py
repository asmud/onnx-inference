import asyncio
import hashlib
import json
import logging
import pickle
from typing import Any, Dict, Optional, Union
import redis.asyncio as redis
from redis.asyncio import Redis
import numpy as np

from .config import settings

logger = logging.getLogger(__name__)


class RedisCache:
    def __init__(self):
        self.redis: Optional[Redis] = None
        self.is_connected = False
        self._connection_pool = None
    
    async def connect(self) -> None:
        """Establish Redis connection."""
        try:
            # Create connection pool
            self._connection_pool = redis.ConnectionPool.from_url(
                settings.redis_url,
                max_connections=settings.redis_max_connections,
                retry_on_timeout=True,
                socket_timeout=settings.redis_timeout,
                socket_connect_timeout=settings.redis_timeout,
            )
            
            self.redis = redis.Redis(connection_pool=self._connection_pool)
            
            # Test connection
            await self.redis.ping()
            self.is_connected = True
            
            logger.info(f"Connected to Redis at {settings.redis_host}:{settings.redis_port}")
            
        except Exception as e:
            logger.warning(f"Failed to connect to Redis: {e}. Caching will be disabled.")
            self.is_connected = False
    
    async def disconnect(self) -> None:
        """Close Redis connection."""
        if self.redis:
            await self.redis.close()
        if self._connection_pool:
            await self._connection_pool.disconnect()
        self.is_connected = False
        logger.info("Disconnected from Redis")
    
    def _generate_cache_key(self, prefix: str, data: Any) -> str:
        """Generate a cache key from data."""
        if isinstance(data, dict):
            # Sort dict to ensure consistent key generation
            sorted_data = json.dumps(data, sort_keys=True)
        elif isinstance(data, str):
            sorted_data = data
        else:
            sorted_data = str(data)
        
        hash_obj = hashlib.sha256(sorted_data.encode())
        return f"{prefix}:{hash_obj.hexdigest()[:16]}"
    
    def _serialize_numpy(self, data: Dict[str, Union[np.ndarray, Any]]) -> bytes:
        """Serialize data containing numpy arrays."""
        # Convert numpy arrays to lists for JSON serialization
        serializable_data = {}
        for key, value in data.items():
            if isinstance(value, np.ndarray):
                serializable_data[key] = {
                    "_type": "numpy_array",
                    "data": value.tolist(),
                    "shape": value.shape,
                    "dtype": str(value.dtype)
                }
            else:
                serializable_data[key] = value
        
        return pickle.dumps(serializable_data)
    
    def _deserialize_numpy(self, data: bytes) -> Dict[str, Union[np.ndarray, Any]]:
        """Deserialize data containing numpy arrays."""
        serializable_data = pickle.loads(data)
        
        # Convert back to numpy arrays
        result_data = {}
        for key, value in serializable_data.items():
            if isinstance(value, dict) and value.get("_type") == "numpy_array":
                result_data[key] = np.array(
                    value["data"], 
                    dtype=value["dtype"]
                ).reshape(value["shape"])
            else:
                result_data[key] = value
        
        return result_data
    
    async def get_inference_result(
        self, 
        model_inputs: Dict[str, np.ndarray]
    ) -> Optional[Dict[str, np.ndarray]]:
        """Get cached inference result."""
        if not self.is_connected:
            return None
        
        try:
            cache_key = self._generate_cache_key("inference", model_inputs)
            cached_data = await self.redis.get(cache_key)
            
            if cached_data:
                result = self._deserialize_numpy(cached_data)
                logger.debug(f"Cache hit for key: {cache_key}")
                return result
            
            logger.debug(f"Cache miss for key: {cache_key}")
            return None
            
        except Exception as e:
            logger.warning(f"Error retrieving from cache: {e}")
            return None
    
    async def set_inference_result(
        self,
        model_inputs: Dict[str, np.ndarray],
        model_outputs: Dict[str, np.ndarray],
        ttl: Optional[int] = None
    ) -> None:
        """Cache inference result."""
        if not self.is_connected:
            return
        
        try:
            cache_key = self._generate_cache_key("inference", model_inputs)
            serialized_data = self._serialize_numpy(model_outputs)
            ttl = ttl or settings.redis_cache_ttl
            
            await self.redis.setex(cache_key, ttl, serialized_data)
            logger.debug(f"Cached result with key: {cache_key}, TTL: {ttl}s")
            
        except Exception as e:
            logger.warning(f"Error caching result: {e}")
    
    async def get_chat_completion(
        self, 
        request_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Get cached chat completion result."""
        if not self.is_connected:
            return None
        
        try:
            # Remove non-deterministic fields from cache key
            cacheable_data = request_data.copy()
            cacheable_data.pop("stream", None)  # Streaming doesn't affect result
            
            cache_key = self._generate_cache_key("chat_completion", cacheable_data)
            cached_data = await self.redis.get(cache_key)
            
            if cached_data:
                result = json.loads(cached_data)
                logger.debug(f"Chat completion cache hit for key: {cache_key}")
                return result
            
            logger.debug(f"Chat completion cache miss for key: {cache_key}")
            return None
            
        except Exception as e:
            logger.warning(f"Error retrieving chat completion from cache: {e}")
            return None
    
    async def set_chat_completion(
        self,
        request_data: Dict[str, Any],
        response_data: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> None:
        """Cache chat completion result."""
        if not self.is_connected:
            return
        
        try:
            # Remove non-deterministic fields from cache key
            cacheable_data = request_data.copy()
            cacheable_data.pop("stream", None)
            
            cache_key = self._generate_cache_key("chat_completion", cacheable_data)
            serialized_data = json.dumps(response_data)
            ttl = ttl or settings.redis_cache_ttl
            
            await self.redis.setex(cache_key, ttl, serialized_data)
            logger.debug(f"Cached chat completion with key: {cache_key}, TTL: {ttl}s")
            
        except Exception as e:
            logger.warning(f"Error caching chat completion: {e}")
    
    async def invalidate_pattern(self, pattern: str) -> int:
        """Invalidate cache entries matching pattern."""
        if not self.is_connected:
            return 0
        
        try:
            keys = await self.redis.keys(pattern)
            if keys:
                deleted_count = await self.redis.delete(*keys)
                logger.info(f"Invalidated {deleted_count} cache entries matching pattern: {pattern}")
                return deleted_count
            return 0
            
        except Exception as e:
            logger.warning(f"Error invalidating cache pattern {pattern}: {e}")
            return 0
    
    async def clear_all(self) -> None:
        """Clear all cache entries."""
        if not self.is_connected:
            return
        
        try:
            await self.redis.flushdb()
            logger.info("Cleared all cache entries")
            
        except Exception as e:
            logger.warning(f"Error clearing cache: {e}")
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        logger.info("get_stats called")
        if not self.is_connected:
            logger.info("Redis not connected, returning disconnected status")
            return {"status": "disconnected"}
        
        logger.info("Redis is connected, attempting to get info...")
        try:
            # Use asyncio executor to run Redis info in thread to prevent blocking
            logger.info("Getting event loop...")
            loop = asyncio.get_event_loop()
            logger.info("Running Redis info in executor...")
            info = await loop.run_in_executor(None, self._get_redis_info_sync)
            logger.info("Redis info completed successfully")
            return {
                "status": "connected",
                "redis_version": info.get("redis_version"),
                "used_memory": info.get("used_memory"),
                "used_memory_human": info.get("used_memory_human"),
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0),
                "total_commands_processed": info.get("total_commands_processed", 0),
                "connected_clients": info.get("connected_clients", 0),
                "hit_rate": (
                    info.get("keyspace_hits", 0) / 
                    (info.get("keyspace_hits", 0) + info.get("keyspace_misses", 1))
                ),
            }
            
        except asyncio.TimeoutError:
            logger.warning("Redis info() call timed out after 5 seconds")
            return {"status": "timeout", "error": "Redis info timeout"}
        except Exception as e:
            logger.warning(f"Error getting cache stats: {e}")
            return {"status": "error", "error": str(e)}
    
    def _get_redis_info_sync(self) -> Dict[str, Any]:
        """Synchronous Redis info call to run in executor."""
        import redis as sync_redis
        logger.info("Starting sync Redis info call...")
        try:
            # Create a synchronous Redis connection for this operation using the redis_url
            logger.info(f"Creating sync Redis client from URL: {settings.redis_url}")
            sync_client = sync_redis.from_url(
                settings.redis_url,
                socket_timeout=1.0,  # 1 second timeout
                socket_connect_timeout=1.0
            )
            logger.info("Calling sync_client.info()...")
            result = sync_client.info()
            logger.info("sync_client.info() completed successfully")
            return result
        except Exception as e:
            logger.error(f"Sync Redis info failed: {e}")
            raise e
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform cache health check."""
        if not self.redis:
            return {"status": "unhealthy", "error": "Not connected"}
        
        try:
            # Test basic operations
            test_key = "health_check_test"
            await self.redis.setex(test_key, 10, "test_value")
            value = await self.redis.get(test_key)
            await self.redis.delete(test_key)
            
            if value == b"test_value":
                return {
                    "status": "healthy",
                    "connected": self.is_connected,
                    "redis_host": settings.redis_host,
                    "redis_port": settings.redis_port,
                }
            else:
                return {"status": "unhealthy", "error": "Test operation failed"}
                
        except Exception as e:
            return {"status": "unhealthy", "error": str(e)}


# Global cache instance
redis_cache = RedisCache()