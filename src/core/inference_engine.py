import asyncio
import time
from typing import Any, Dict, List, Optional, Union
import logging
import numpy as np
from pathlib import Path
import onnxruntime as ort
from concurrent.futures import ThreadPoolExecutor
import threading
import psutil
from collections import OrderedDict

from ..utils.device_detector import get_device_detector
from .config import settings

logger = logging.getLogger(__name__)


class ONNXInferenceEngine:
    def __init__(self, model_path: str = None):
        self.model_path = model_path or settings.model_path
        self.session: Optional[ort.InferenceSession] = None
        self.input_names: List[str] = []
        self.output_names: List[str] = []
        self.input_shapes: Dict[str, tuple] = {}
        self.output_shapes: Dict[str, tuple] = {}
        self.is_ready = False
        self.load_time: Optional[float] = None
        self._executor = ThreadPoolExecutor(max_workers=settings.async_pool_size)
        self._lock = threading.Lock()
        
        # Performance monitoring
        self.inference_count = 0
        self.total_inference_time = 0.0
        self.cache_hits = 0
        self.cache_misses = 0
        
        # LLM-specific optimizations
        self.kv_cache: Dict[str, Any] = {}
        self.kv_cache_size = 0  # Current cache size in bytes
        self.max_cache_size = settings.model_cache_size * 1024 * 1024  # Convert MB to bytes
        self.sequence_cache: OrderedDict = OrderedDict()  # LRU cache for sequence contexts
        self.is_llm_model = False
        self.supports_kv_cache = False
        
        # Memory monitoring
        self.peak_memory_usage = 0
        self.current_memory_usage = 0
    
    async def initialize(self) -> None:
        """Initialize the ONNX model asynchronously."""
        start_time = time.time()
        
        try:
            # Validate model file exists
            if not Path(self.model_path).exists():
                raise FileNotFoundError(f"Model file not found: {self.model_path}")
            
            # Get execution providers based on device settings
            providers = get_device_detector().get_execution_providers(settings.model_device)
            valid_providers, invalid_providers = get_device_detector().validate_provider_options(providers)
            
            if invalid_providers:
                logger.warning(f"Invalid providers ignored: {invalid_providers}")
            
            logger.info(f"Using execution providers: {valid_providers}")
            
            # Configure session options for performance
            sess_options = ort.SessionOptions()
            sess_options.inter_op_num_threads = min(psutil.cpu_count(logical=False), 4)
            sess_options.intra_op_num_threads = min(psutil.cpu_count(logical=True), 8)
            sess_options.execution_mode = ort.ExecutionMode.ORT_PARALLEL
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            
            # LLM-specific optimizations
            sess_options.add_session_config_entry("session.enable_memory_pattern", "1")
            sess_options.add_session_config_entry("session.use_env_allocators", "1")
            
            # Enable KV cache optimizations for transformers
            sess_options.add_session_config_entry("session.set_denormal_as_zero", "1")
            sess_options.add_session_config_entry("session.enable_cpu_mem_arena", "1")
            
            # Memory management for large models
            cache_size_config = str(self.max_cache_size)
            sess_options.add_session_config_entry("session.memory_limit_mb", cache_size_config)
            
            # Enable profiling if requested
            if settings.profile_enabled:
                sess_options.enable_profiling = True
            
            # Load model in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            self.session = await loop.run_in_executor(
                self._executor,
                self._load_model,
                sess_options,
                valid_providers
            )
            
            # Extract model metadata
            self._extract_model_info()
            
            # Detect if this is an LLM model with KV cache support
            self._detect_llm_features()
            
            self.load_time = time.time() - start_time
            self.is_ready = True
            
            logger.info(
                f"Model loaded successfully in {self.load_time:.2f}s. "
                f"Inputs: {self.input_names}, Outputs: {self.output_names}. "
                f"LLM features: KV-Cache={self.supports_kv_cache}, Max cache size={self.max_cache_size // (1024*1024)}MB"
            )
            
        except Exception as e:
            logger.error(f"Failed to initialize ONNX model: {e}")
            raise
    
    def _load_model(self, sess_options: ort.SessionOptions, providers: List[str]) -> ort.InferenceSession:
        """Load ONNX model with given options (runs in thread pool)."""
        return ort.InferenceSession(
            self.model_path,
            sess_options=sess_options,
            providers=providers
        )
    
    def _extract_model_info(self) -> None:
        """Extract model input/output information."""
        if not self.session:
            return
        
        # Get input information
        for input_meta in self.session.get_inputs():
            self.input_names.append(input_meta.name)
            self.input_shapes[input_meta.name] = input_meta.shape
        
        # Get output information
        for output_meta in self.session.get_outputs():
            self.output_names.append(output_meta.name)
            self.output_shapes[output_meta.name] = output_meta.shape
    
    async def infer(
        self,
        inputs: Dict[str, np.ndarray],
        timeout: Optional[float] = None
    ) -> Dict[str, np.ndarray]:
        """Run inference asynchronously."""
        if not self.is_ready or not self.session:
            raise RuntimeError("Model not initialized")
        
        timeout = timeout or settings.model_timeout
        start_time = time.time()
        
        try:
            # Validate inputs
            self._validate_inputs(inputs)
            
            # Run inference in thread pool
            loop = asyncio.get_event_loop()
            outputs = await asyncio.wait_for(
                loop.run_in_executor(
                    self._executor,
                    self._run_inference,
                    inputs
                ),
                timeout=timeout
            )
            
            # Update performance metrics
            inference_time = time.time() - start_time
            with self._lock:
                self.inference_count += 1
                self.total_inference_time += inference_time
            
            return outputs
            
        except asyncio.TimeoutError:
            logger.error(f"Inference timeout after {timeout}s")
            raise
        except Exception as e:
            logger.error(f"Inference failed: {e}")
            raise
    
    def _run_inference(self, inputs: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
        """Run actual ONNX inference (runs in thread pool)."""
        outputs = self.session.run(self.output_names, inputs)
        return {name: output for name, output in zip(self.output_names, outputs)}
    
    def _validate_inputs(self, inputs: Dict[str, np.ndarray]) -> None:
        """Validate input tensors."""
        if not inputs:
            raise ValueError("No inputs provided")
        
        for name in self.input_names:
            if name not in inputs:
                raise ValueError(f"Missing required input: {name}")
        
        for name, tensor in inputs.items():
            if name not in self.input_names:
                raise ValueError(f"Unexpected input: {name}")
            
            if not isinstance(tensor, np.ndarray):
                raise TypeError(f"Input {name} must be numpy.ndarray")
            
            expected_shape = self.input_shapes[name]
            # Allow dynamic batch size (first dimension can be -1 or dynamic)
            if len(expected_shape) > 0 and expected_shape[0] not in (-1, None):
                if tensor.shape[0] > settings.model_max_batch_size:
                    raise ValueError(
                        f"Batch size {tensor.shape[0]} exceeds maximum {settings.model_max_batch_size}"
                    )
    
    async def batch_infer(
        self,
        batch_inputs: List[Dict[str, np.ndarray]],
        timeout: Optional[float] = None
    ) -> List[Dict[str, np.ndarray]]:
        """Run batch inference."""
        if not batch_inputs:
            return []
        
        if len(batch_inputs) > settings.model_max_batch_size:
            raise ValueError(f"Batch size {len(batch_inputs)} exceeds maximum {settings.model_max_batch_size}")
        
        # For now, run sequentially - can be optimized for true batching later
        results = []
        for inputs in batch_inputs:
            result = await self.infer(inputs, timeout)
            results.append(result)
        
        return results
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information."""
        if not self.session:
            return {}
        
        providers = [provider for provider in self.session.get_providers()]
        
        return {
            "model_path": self.model_path,
            "is_ready": self.is_ready,
            "load_time": self.load_time,
            "input_names": self.input_names,
            "output_names": self.output_names,
            "input_shapes": self.input_shapes,
            "output_shapes": self.output_shapes,
            "providers": providers,
            "active_provider": providers[0] if providers else None,
        }
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics."""
        with self._lock:
            avg_inference_time = (
                self.total_inference_time / self.inference_count 
                if self.inference_count > 0 else 0.0
            )
            
            return {
                "inference_count": self.inference_count,
                "total_inference_time": self.total_inference_time,
                "average_inference_time": avg_inference_time,
                "cache_hits": self.cache_hits,
                "cache_misses": self.cache_misses,
                "cache_hit_rate": (
                    self.cache_hits / (self.cache_hits + self.cache_misses)
                    if (self.cache_hits + self.cache_misses) > 0 else 0.0
                ),
                "kv_cache_stats": self.get_cache_stats(),
                "model_timeout_seconds": settings.model_timeout,
                "max_batch_size": settings.model_max_batch_size,
                "configured_cache_size_mb": settings.model_cache_size,
            }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check."""
        health_status = {
            "status": "healthy" if self.is_ready else "unhealthy",
            "is_ready": self.is_ready,
            "model_loaded": self.session is not None,
            "load_time": self.load_time,
        }
        
        if self.is_ready and self.session:
            try:
                # Try a dummy inference if model expects it
                # This is model-specific and should be adapted
                health_status["providers"] = self.session.get_providers()
                health_status["active_provider"] = self.session.get_providers()[0]
            except Exception as e:
                health_status["status"] = "degraded"
                health_status["error"] = str(e)
        
        return health_status
    
    def _detect_llm_features(self) -> None:
        """Detect if the model is an LLM with KV cache support."""
        if not self.session:
            return
        
        # Check for common LLM input patterns
        llm_indicators = {
            'input_ids', 'attention_mask', 'position_ids', 'past_key_values',
            'past_key', 'past_value', 'present_key', 'present_value'
        }
        
        input_set = set(self.input_names)
        output_set = set(self.output_names)
        
        # Detect LLM model
        if any(indicator in input_set for indicator in ['input_ids', 'attention_mask']):
            self.is_llm_model = True
            logger.info("Detected LLM model architecture")
        
        # Detect KV cache support
        kv_indicators = {'past_key_values', 'past_key', 'past_value', 'present_key', 'present_value'}
        if any(indicator in (input_set | output_set) for indicator in kv_indicators):
            self.supports_kv_cache = True
            logger.info("Model supports KV cache optimization")
    
    def _manage_kv_cache(self, sequence_id: str, kv_data: Optional[Dict] = None) -> Optional[Dict]:
        """Manage KV cache with LRU eviction based on MODEL_CACHE_SIZE."""
        with self._lock:
            if kv_data is None:
                # Retrieve from cache
                if sequence_id in self.sequence_cache:
                    # Move to end (most recently used)
                    value = self.sequence_cache.pop(sequence_id)
                    self.sequence_cache[sequence_id] = value
                    self.cache_hits += 1
                    return value
                else:
                    self.cache_misses += 1
                    return None
            else:
                # Store in cache with size management
                estimated_size = self._estimate_cache_entry_size(kv_data)
                
                # Remove old entries if cache would exceed limit
                while (self.kv_cache_size + estimated_size > self.max_cache_size 
                       and self.sequence_cache):
                    # Remove least recently used item
                    oldest_key, oldest_value = self.sequence_cache.popitem(last=False)
                    removed_size = self._estimate_cache_entry_size(oldest_value)
                    self.kv_cache_size -= removed_size
                    logger.debug(f"Evicted KV cache entry {oldest_key} ({removed_size} bytes)")
                
                # Add new entry
                if estimated_size <= self.max_cache_size:
                    self.sequence_cache[sequence_id] = kv_data
                    self.kv_cache_size += estimated_size
                    logger.debug(f"Cached KV entry {sequence_id} ({estimated_size} bytes)")
                
                return kv_data
    
    def _estimate_cache_entry_size(self, data: Dict) -> int:
        """Estimate memory size of a cache entry."""
        if not isinstance(data, dict):
            return 0
        
        total_size = 0
        for key, value in data.items():
            if isinstance(value, np.ndarray):
                total_size += value.nbytes
            elif isinstance(value, (list, tuple)):
                for item in value:
                    if isinstance(item, np.ndarray):
                        total_size += item.nbytes
        
        return total_size
    
    def clear_kv_cache(self) -> None:
        """Clear all KV cache entries."""
        with self._lock:
            self.sequence_cache.clear()
            self.kv_cache_size = 0
            logger.info("KV cache cleared")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get detailed cache statistics."""
        with self._lock:
            return {
                "cache_entries": len(self.sequence_cache),
                "cache_size_bytes": self.kv_cache_size,
                "cache_size_mb": self.kv_cache_size / (1024 * 1024),
                "max_cache_size_mb": self.max_cache_size / (1024 * 1024),
                "cache_utilization": self.kv_cache_size / self.max_cache_size if self.max_cache_size > 0 else 0,
                "cache_hits": self.cache_hits,
                "cache_misses": self.cache_misses,
                "hit_rate": self.cache_hits / (self.cache_hits + self.cache_misses) if (self.cache_hits + self.cache_misses) > 0 else 0,
                "supports_kv_cache": self.supports_kv_cache,
                "is_llm_model": self.is_llm_model
            }
    
    async def shutdown(self) -> None:
        """Shutdown the inference engine."""
        logger.info("Shutting down ONNX inference engine...")
        
        if self.session:
            # ONNX Runtime sessions don't need explicit cleanup
            self.session = None
        
        if self._executor:
            self._executor.shutdown(wait=True)
        
        self.is_ready = False
        logger.info("ONNX inference engine shutdown complete")


# Global inference engine instance
inference_engine = ONNXInferenceEngine()