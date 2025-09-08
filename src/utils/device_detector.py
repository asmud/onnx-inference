import platform
import sys
from typing import List, Tuple, Optional
import logging
import psutil

logger = logging.getLogger(__name__)


class DeviceDetector:
    def __init__(self):
        self.platform = platform.system().lower()
        self.available_providers = []
        self.best_provider = None
        self.device_info = {}
        self._detect_devices()
    
    def _detect_devices(self) -> None:
        """Detect available execution providers and device capabilities."""
        self._detect_cpu()
        self._detect_cuda()
        self._detect_mps()
        self._detect_coreml()
        self._select_best_provider()
    
    def _detect_cpu(self) -> None:
        """CPU is always available."""
        
        self.available_providers.append("CPUExecutionProvider")
        self.device_info["cpu"] = {
            "cores": psutil.cpu_count(logical=True),
            "physical_cores": psutil.cpu_count(logical=False),
            "frequency": self._safe_cpu_freq(),
        }
        logger.info(f"CPU detected: {self.device_info['cpu']}")
    
    def _safe_cpu_freq(self) -> Optional[float]:
        """Safely get CPU frequency, handling macOS permission issues."""
        try:
            cpu_freq = psutil.cpu_freq()
            return cpu_freq.max if cpu_freq else None
        except (FileNotFoundError, PermissionError, OSError):
            # macOS often doesn't provide CPU frequency info
            return None
    
    def _detect_cuda(self) -> None:
        """Detect NVIDIA CUDA capability."""
        try:
            import torch
            if torch.cuda.is_available():
                self.available_providers.append("CUDAExecutionProvider")
                device_count = torch.cuda.device_count()
                current_device = torch.cuda.current_device()
                device_props = torch.cuda.get_device_properties(current_device)
                
                self.device_info["cuda"] = {
                    "device_count": device_count,
                    "current_device": current_device,
                    "device_name": device_props.name,
                    "compute_capability": f"{device_props.major}.{device_props.minor}",
                    "total_memory": device_props.total_memory,
                    "multi_processor_count": device_props.multi_processor_count,
                }
                logger.info(f"CUDA detected: {self.device_info['cuda']}")
        except (ImportError, Exception) as e:
            logger.debug(f"CUDA not available: {e}")
    
    def _detect_mps(self) -> None:
        """Detect Apple Metal Performance Shaders (MPS) for macOS."""
        if self.platform == "darwin":
            try:
                import torch
                if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                    # For ONNX Runtime, use CoreMLExecutionProvider instead of MPS
                    # as MPS is primarily for PyTorch
                    self.device_info["mps"] = {
                        "available": True,
                        "device": "mps",
                    }
                    logger.info("Apple MPS detected (will use CoreML for ONNX)")
            except (ImportError, Exception) as e:
                logger.debug(f"MPS not available: {e}")
    
    def _detect_coreml(self) -> None:
        """Detect Apple CoreML capability on macOS."""
        if self.platform == "darwin":
            try:
                # Check if we're on macOS 10.13+ (required for CoreML)
                import platform
                version = platform.mac_ver()[0]
                if version:
                    # For Apple Silicon, CoreML is highly recommended
                    processor = platform.processor()
                    is_apple_silicon = processor == 'arm' or 'arm' in processor.lower()
                    
                    major, minor = map(int, version.split(".")[:2])
                    if major >= 11 or (major == 10 and minor >= 13):
                        self.available_providers.append("CoreMLExecutionProvider")
                        self.device_info["coreml"] = {
                            "available": True,
                            "macos_version": version,
                            "processor": processor,
                            "is_apple_silicon": is_apple_silicon,
                        }
                        logger.info(f"CoreML detected: {self.device_info['coreml']}")
            except Exception as e:
                logger.debug(f"CoreML not available: {e}")
    
    def _select_best_provider(self) -> None:
        """Select the best execution provider based on available hardware."""
        priority_order = [
            "CUDAExecutionProvider",    # NVIDIA GPU (highest priority)
            "CoreMLExecutionProvider",  # Apple Silicon/Intel with CoreML
            "CPUExecutionProvider",     # CPU (fallback)
        ]
        
        for provider in priority_order:
            if provider in self.available_providers:
                self.best_provider = provider
                break
        
        logger.info(f"Selected best provider: {self.best_provider}")
    
    def get_execution_providers(self, device_preference: str = "auto") -> List[str]:
        """Get ordered list of execution providers based on preference."""
        if device_preference == "auto":
            return self.available_providers
        elif device_preference == "cpu":
            return ["CPUExecutionProvider"]
        elif device_preference == "cuda":
            if "CUDAExecutionProvider" in self.available_providers:
                return ["CUDAExecutionProvider", "CPUExecutionProvider"]
            else:
                logger.warning("CUDA requested but not available, falling back to CPU")
                return ["CPUExecutionProvider"]
        elif device_preference == "mps" or device_preference == "coreml":
            if "CoreMLExecutionProvider" in self.available_providers:
                return ["CoreMLExecutionProvider", "CPUExecutionProvider"]
            else:
                logger.warning("CoreML/MPS requested but not available, falling back to CPU")
                return ["CPUExecutionProvider"]
        else:
            logger.warning(f"Unknown device preference: {device_preference}, using auto")
            return self.available_providers
    
    def get_device_info(self) -> dict:
        """Get detailed device information."""
        return {
            "platform": self.platform,
            "available_providers": self.available_providers,
            "best_provider": self.best_provider,
            "device_details": self.device_info,
        }
    
    def validate_provider_options(self, providers: List[str]) -> Tuple[List[str], List[str]]:
        """Validate and filter provider options."""
        valid_providers = []
        invalid_providers = []
        
        for provider in providers:
            if provider in self.available_providers:
                valid_providers.append(provider)
            else:
                invalid_providers.append(provider)
        
        if not valid_providers:
            valid_providers = ["CPUExecutionProvider"]
            logger.warning("No valid providers found, falling back to CPU")
        
        return valid_providers, invalid_providers


# Global device detector instance - lazy loaded
device_detector = None

def get_device_detector():
    """Get the global device detector instance, creating it if needed."""
    global device_detector
    if device_detector is None:
        device_detector = DeviceDetector()
    return device_detector