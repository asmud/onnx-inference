import asyncio
import json
import logging
import time
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from ..core.openai_models import (
    ChatCompletionRequest, ChatCompletionResponse, ChatCompletionChoice,
    CompletionRequest, CompletionResponse, CompletionChoice,
    ChatCompletionStreamResponse, ChatCompletionStreamChoice,
    ModelsResponse, ModelInfo, HealthResponse, Usage,
    ResponseRequest, ResponseResponse, ResponseChoice,
    ErrorResponse, ChatMessage
)
from ..core.inference_engine import inference_engine
from ..core.redis_cache import redis_cache
from ..core.config import settings
from ..utils.device_detector import get_device_detector

logger = logging.getLogger(__name__)
router = APIRouter()


def estimate_tokens(text: str) -> int:
    """Simple token estimation (roughly 4 characters per token)."""
    return max(1, len(text) // 4)


def create_usage(prompt_text: str, completion_text: str) -> Usage:
    """Create usage statistics."""
    prompt_tokens = estimate_tokens(prompt_text)
    completion_tokens = estimate_tokens(completion_text)
    return Usage(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=prompt_tokens + completion_tokens
    )


async def run_onnx_inference(
    messages: List[ChatMessage], 
    temperature: Optional[float] = None,
    top_p: Optional[float] = None,
    max_tokens: Optional[int] = None
) -> str:
    """Enhanced ONNX inference with LLM parameter support."""
    # Apply default values from settings if not specified
    effective_temperature = temperature if temperature is not None else settings.default_temperature
    effective_top_p = top_p if top_p is not None else settings.default_top_p
    effective_max_tokens = max_tokens if max_tokens is not None else settings.max_tokens
    
    # Log inference parameters for monitoring
    logger.debug(
        f"Inference parameters: temperature={effective_temperature}, "
        f"top_p={effective_top_p}, max_tokens={effective_max_tokens}"
    )
    
    if not messages:
        return "Hello! How can I help you today?"
    
    # For now, use enhanced mock logic that considers parameters
    # In a real implementation, these parameters would be passed to the ONNX model
    last_message = messages[-1].content
    
    # Simulate temperature effect on response variety
    if effective_temperature < 0.3:
        # Low temperature: more deterministic responses
        if "hello" in last_message.lower():
            return "Hello! I'm an AI assistant powered by ONNX. How can I help you?"
        elif "how are you" in last_message.lower():
            return "I'm functioning optimally on the ONNX runtime."
        else:
            return f"I can assist you with: {last_message}"
    
    elif effective_temperature > 1.0:
        # High temperature: more creative/varied responses
        creative_responses = [
            f"Fascinating question about '{last_message}'! Let me explore this with you.",
            f"That's an intriguing topic - '{last_message}'. Here's my perspective...",
            f"Great minds think about '{last_message}'! Here's what comes to mind..."
        ]
        import random
        return random.choice(creative_responses)
    
    else:
        # Medium temperature: balanced responses
        if "hello" in last_message.lower():
            return f"Hello! I'm an AI assistant running on ONNX with {get_device_detector().best_provider}. How can I help?"
        elif "how are you" in last_message.lower():
            return "I'm doing well, thank you! Running efficiently on optimized ONNX runtime with dynamic parameters."
        elif "what" in last_message.lower() and ("model" in last_message.lower() or "you" in last_message.lower()):
            return f"I'm running on an ONNX model with {get_device_detector().best_provider} for inference, configured with temperature={effective_temperature} and top_p={effective_top_p}."
        else:
            return f"I understand you're asking about: '{last_message}'. This response was generated with temperature={effective_temperature} for balanced creativity and coherence."
    
    # TODO: Replace with actual ONNX model inference that uses:
    # - effective_temperature for sampling temperature
    # - effective_top_p for nucleus sampling 
    # - effective_max_tokens for output length control


@router.post(
    "/chat/completions", 
    response_model=ChatCompletionResponse,
    summary="Create a chat completion",
    description="""
    Creates a model response for the given chat conversation. This endpoint is fully compatible 
    with OpenAI's chat completions API.
    
    **Features:**
    - Supports both streaming and non-streaming responses
    - Compatible with OpenAI client libraries
    - Intelligent caching for identical requests
    - Automatic token counting and usage tracking
    - Support for multiple message roles (system, user, assistant, developer)
    
    **Parameters:**
    - `model`: The model to use for completion
    - `messages`: List of messages in the conversation
    - `temperature`: Controls randomness (0.0 to 2.0)
    - `max_tokens`: Maximum tokens in completion
    - `stream`: Enable streaming response
    """,
    tags=["default"],
    responses={
        200: {"description": "Successful completion"},
        400: {"description": "Invalid request parameters"},
        429: {"description": "Rate limit exceeded"},
        500: {"description": "Internal server error"}
    }
)
async def create_chat_completion(request: ChatCompletionRequest) -> ChatCompletionResponse:
    """Create a chat completion (OpenAI compatible)."""
    try:
        # Check cache first
        request_dict = request.dict()
        cached_response = await redis_cache.get_chat_completion(request_dict)
        if cached_response:
            return ChatCompletionResponse(**cached_response)
        
        # Run inference with parameters
        start_time = time.time()
        completion_text = await run_onnx_inference(
            messages=request.messages,
            temperature=request.temperature,
            top_p=request.top_p,
            max_tokens=request.max_tokens or request.max_completion_tokens
        )
        inference_time = time.time() - start_time
        
        # Create response
        prompt_text = " ".join([msg.content for msg in request.messages])
        usage = create_usage(prompt_text, completion_text)
        
        choice = ChatCompletionChoice(
            index=0,
            message=ChatMessage(role="assistant", content=completion_text),
            finish_reason="stop"
        )
        
        response = ChatCompletionResponse(
            model=request.model,
            choices=[choice],
            usage=usage
        )
        
        # Cache response
        response_dict = response.dict()
        await redis_cache.set_chat_completion(request_dict, response_dict)
        
        logger.info(f"Chat completion processed in {inference_time:.3f}s")
        return response
        
    except Exception as e:
        logger.error(f"Error in chat completion: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/completions", response_model=ChatCompletionResponse)
async def create_chat_completion_stream(request: ChatCompletionRequest):
    """Create a streaming chat completion (OpenAI compatible)."""
    if not request.stream:
        return await create_chat_completion(request)
    
    async def generate_stream():
        try:
            # Get full response first with parameters
            completion_text = await run_onnx_inference(
                messages=request.messages,
                temperature=request.temperature,
                top_p=request.top_p,
                max_tokens=request.max_tokens or request.max_completion_tokens
            )
            
            # Stream the response word by word
            words = completion_text.split()
            response_id = f"chatcmpl-{uuid.uuid4().hex}"
            created = int(time.time())
            
            for i, word in enumerate(words):
                chunk = ChatCompletionStreamResponse(
                    id=response_id,
                    created=created,
                    model=request.model,
                    choices=[ChatCompletionStreamChoice(
                        index=0,
                        delta={"content": word + " " if i < len(words) - 1 else word},
                        finish_reason=None
                    )]
                )
                
                yield f"data: {chunk.json()}\n\n"
                await asyncio.sleep(0.05)  # Simulate streaming delay
            
            # Send final chunk
            final_chunk = ChatCompletionStreamResponse(
                id=response_id,
                created=created,
                model=request.model,
                choices=[ChatCompletionStreamChoice(
                    index=0,
                    delta={},
                    finish_reason="stop"
                )]
            )
            
            yield f"data: {final_chunk.json()}\n\n"
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            logger.error(f"Error in streaming chat completion: {e}")
            error_chunk = {
                "error": {
                    "message": str(e),
                    "type": "internal_error",
                    "code": "internal_error"
                }
            }
            yield f"data: {json.dumps(error_chunk)}\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/plain",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"}
    )


@router.post(
    "/completions", 
    response_model=CompletionResponse,
    summary="Create a text completion",
    description="""
    Creates a completion for the provided prompt and parameters. This endpoint is compatible
    with OpenAI's legacy completions API.
    
    **Use Cases:**
    - Text completion and generation
    - Code completion
    - Creative writing assistance
    - Text summarization
    """,
    tags=["default"],
    responses={
        200: {"description": "Successful completion"},
        400: {"description": "Invalid request parameters"},
        500: {"description": "Internal server error"}
    }
)
async def create_completion(request: CompletionRequest) -> CompletionResponse:
    """Create a text completion (OpenAI compatible)."""
    try:
        # Handle both string and list prompts
        if isinstance(request.prompt, list):
            prompt_text = " ".join(request.prompt)
        else:
            prompt_text = request.prompt
        
        # Convert text completion to chat format for unified processing
        messages = [ChatMessage(role="user", content=prompt_text)]
        completion_text = await run_onnx_inference(
            messages=messages,
            temperature=request.temperature,
            top_p=request.top_p,
            max_tokens=request.max_tokens
        )
        
        usage = create_usage(prompt_text, completion_text)
        
        choice = CompletionChoice(
            text=completion_text,
            index=0,
            finish_reason="stop"
        )
        
        response = CompletionResponse(
            model=request.model,
            choices=[choice],
            usage=usage
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Error in text completion: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/responses", 
    response_model=ResponseResponse,
    summary="Create a response",
    description="""Create a response using the new OpenAI API endpoint.""",
    tags=["default"],
    responses={
        200: {"description": "Successful response"},
        400: {"description": "Invalid request parameters"},
        500: {"description": "Internal server error"}
    }
)
async def create_response(request: ResponseRequest) -> ResponseResponse:
    """Create a response (New OpenAI API endpoint)."""
    try:
        # Convert to chat format for processing
        messages = [ChatMessage(role="user", content=request.input)]
        completion_text = await run_onnx_inference(
            messages=messages,
            temperature=None,  # ResponseRequest doesn't have temperature, will use defaults
            top_p=None,
            max_tokens=None
        )
        
        usage = create_usage(request.input, completion_text)
        
        choice = ResponseChoice(
            index=0,
            message={
                "role": "assistant",
                "content": completion_text
            },
            finish_reason="stop"
        )
        
        response = ResponseResponse(
            model=request.model,
            choices=[choice],
            usage=usage
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Error in response creation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/models", 
    response_model=ModelsResponse,
    summary="List available models",
    description="Returns a list of currently available models for inference.",
    tags=["Models"],
    responses={
        200: {"description": "List of available models"}
    }
)
async def list_models() -> ModelsResponse:
    """List available models (OpenAI compatible)."""
    models = [
        ModelInfo(
            id=settings.default_model_name,
            owned_by="onnx-inference"
        )
    ]
    
    return ModelsResponse(data=models)



@router.get(
    "/models/{model_id}", 
    summary="Get model details and parameters",
    description="Returns details and inference parameters for a specific model by ID.",
    tags=["Models"],
    responses={
        200: {"description": "Model details and parameters"},
        404: {"description": "Model not found"}
    }
)
async def get_model(model_id: str):
    """Get model details and parameters (OpenAI compatible with extensions)."""
    if model_id != settings.default_model_name:
        raise HTTPException(status_code=404, detail="Model not found")
    
    return {
        # Standard OpenAI model info
        "id": model_id,
        "object": "model",
        "created": int(time.time()),
        "owned_by": "onnx-inference",
        "permission": [],
        "root": None,
        "parent": None,
        
        # Extended parameter configuration
        "parameters": {
            "defaults": {
                "temperature": settings.default_temperature,
                "top_p": settings.default_top_p,
                "max_tokens": settings.max_tokens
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
                    "range": [1, settings.max_tokens],
                    "description": "Maximum number of tokens to generate in the completion."
                }
            },
            "openai_compatibility": {
                "supported_parameters": ["temperature", "top_p", "max_tokens", "max_completion_tokens"],
                "fallback_behavior": "Uses environment defaults when parameters not specified in requests"
            }
        }
    }


async def health_check() -> HealthResponse:
    """Health check endpoint."""
    model_status = await inference_engine.health_check()
    cache_status = await redis_cache.health_check()
    device_info = get_device_detector().get_device_info()
    
    # Determine overall status
    status = "healthy"
    if model_status.get("status") != "healthy":
        status = "unhealthy"
    elif cache_status.get("status") not in ["healthy", "disconnected"]:
        status = "degraded"
    
    return HealthResponse(
        status=status,
        model_status=model_status,
        cache_status=cache_status,
        system_info=device_info
    )


async def readiness_check():
    """Readiness check endpoint."""
    if not inference_engine.is_ready:
        raise HTTPException(status_code=503, detail="Service not ready")
    
    return {"status": "ready", "timestamp": int(time.time())}


# /metrics/performance endpoint removed due to Redis async executor hanging issue


@router.get(
    "/metrics/cache",
    summary="Get KV cache statistics",
    description="""
    Returns detailed KV cache and LLM optimization statistics.
    
    **Includes:**
    - KV cache utilization and hit rates
    - LLM model detection status
    - Memory usage statistics
    - Cache performance metrics
    """,
    tags=["Health & Monitoring"],
    responses={
        200: {"description": "Cache statistics"}
    }
)
async def get_cache_metrics():
    """Get KV cache and LLM optimization statistics."""
    cache_stats = inference_engine.get_cache_stats()
    
    return {
        "cache_statistics": cache_stats,
        "model_info": {
            "is_llm_model": cache_stats["is_llm_model"],
            "supports_kv_cache": cache_stats["supports_kv_cache"],
            "max_cache_size_mb": cache_stats["max_cache_size_mb"],
            "current_cache_utilization": f"{cache_stats['cache_utilization']:.2%}"
        },
        "performance": {
            "cache_hit_rate": f"{cache_stats['hit_rate']:.2%}",
            "total_cache_hits": cache_stats["cache_hits"],
            "total_cache_misses": cache_stats["cache_misses"]
        },
        "timestamp": int(time.time())
    }




def setup_health_check_routes():
    """Setup health check routes based on configuration."""
    if settings.health_check_enabled:
        router.add_api_route(
            settings.health_check_endpoint,
            health_check,
            methods=["GET"],
            response_model=HealthResponse,
            summary="Health check",
            description="""
            Returns the current health status of the API and its dependencies.
            
            **Checks:**
            - ONNX model loading status
            - Redis cache connectivity
            - System resource availability
            - Device detection results
            """,
            tags=["Health & Monitoring"],
            responses={
                200: {"description": "Service is healthy"},
                503: {"description": "Service is unhealthy"}
            }
        )
    
    # Always add readiness check (it's essential for container orchestration)
    router.add_api_route(
        settings.ready_check_endpoint,
        readiness_check,
        methods=["GET"],
        summary="Readiness check",
        description="Returns readiness status of the service.",
        tags=["Health & Monitoring"],
        responses={
            200: {"description": "Service is ready"},
            503: {"description": "Service is not ready"}
        }
    )


# Setup health check routes
setup_health_check_routes()