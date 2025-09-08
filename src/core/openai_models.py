from typing import Any, Dict, List, Optional, Union, Literal
from pydantic import BaseModel, Field
import time
import uuid


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant", "developer"] = Field(..., description="The role of the message sender")
    content: str = Field(..., description="The content of the message")
    name: Optional[str] = Field(default=None, description="Optional name of the message sender")
    
    class Config:
        json_schema_extra = {
            "example": {
                "role": "user", 
                "content": "Hello, how can you help me today?"
            }
        }


class ChatCompletionRequest(BaseModel):
    model: str = Field(..., description="The model to use for completion", example="onnx-model")
    messages: List[ChatMessage] = Field(..., description="List of messages in the conversation")
    temperature: Optional[float] = Field(default=0.7, ge=0.0, le=2.0, description="Controls randomness in output")
    top_p: Optional[float] = Field(default=1.0, ge=0.0, le=1.0, description="Controls diversity via nucleus sampling")
    n: Optional[int] = Field(default=1, ge=1, le=10, description="Number of completions to generate")
    stream: Optional[bool] = Field(default=False, description="Enable streaming response")
    stop: Optional[Union[str, List[str]]] = Field(default=None, description="Stop sequences")
    max_tokens: Optional[int] = Field(default=None, gt=0, description="Maximum tokens in completion")
    max_completion_tokens: Optional[int] = Field(default=None, gt=0, description="Maximum completion tokens")
    presence_penalty: Optional[float] = Field(default=0.0, ge=-2.0, le=2.0, description="Presence penalty")
    frequency_penalty: Optional[float] = Field(default=0.0, ge=-2.0, le=2.0, description="Frequency penalty")
    logit_bias: Optional[Dict[str, float]] = Field(default=None, description="Token bias adjustments")
    user: Optional[str] = Field(default=None, description="User identifier")
    tools: Optional[List[Dict[str, Any]]] = Field(default=None, description="Available tools")
    tool_choice: Optional[Union[str, Dict[str, Any]]] = Field(default=None, description="Tool choice strategy")
    reasoning_effort: Optional[str] = Field(default=None, description="Reasoning effort level")
    
    class Config:
        json_schema_extra = {
            "example": {
                "model": "onnx-model",
                "messages": [
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": "Hello, how are you?"}
                ],
                "temperature": 0.7,
                "max_tokens": 150
            }
        }


class CompletionRequest(BaseModel):
    model: str
    prompt: Union[str, List[str]]
    suffix: Optional[str] = None
    max_tokens: Optional[int] = Field(default=16, gt=0)
    temperature: Optional[float] = Field(default=1.0, ge=0.0, le=2.0)
    top_p: Optional[float] = Field(default=1.0, ge=0.0, le=1.0)
    n: Optional[int] = Field(default=1, ge=1, le=10)
    stream: Optional[bool] = False
    logprobs: Optional[int] = Field(default=None, ge=0, le=5)
    echo: Optional[bool] = False
    stop: Optional[Union[str, List[str]]] = None
    presence_penalty: Optional[float] = Field(default=0.0, ge=-2.0, le=2.0)
    frequency_penalty: Optional[float] = Field(default=0.0, ge=-2.0, le=2.0)
    best_of: Optional[int] = Field(default=1, ge=1)
    logit_bias: Optional[Dict[str, float]] = None
    user: Optional[str] = None


class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatCompletionChoice(BaseModel):
    index: int
    message: ChatMessage
    finish_reason: Optional[Literal["stop", "length", "content_filter", "tool_calls"]]


class CompletionChoice(BaseModel):
    text: str
    index: int
    logprobs: Optional[Dict[str, Any]] = None
    finish_reason: Optional[Literal["stop", "length"]]


class ChatCompletionResponse(BaseModel):
    id: str = Field(default_factory=lambda: f"chatcmpl-{uuid.uuid4().hex}")
    object: str = "chat.completion"
    created: int = Field(default_factory=lambda: int(time.time()))
    model: str
    choices: List[ChatCompletionChoice]
    usage: Usage
    system_fingerprint: Optional[str] = None


class CompletionResponse(BaseModel):
    id: str = Field(default_factory=lambda: f"cmpl-{uuid.uuid4().hex}")
    object: str = "text_completion"
    created: int = Field(default_factory=lambda: int(time.time()))
    model: str
    choices: List[CompletionChoice]
    usage: Usage


class ChatCompletionStreamChoice(BaseModel):
    index: int
    delta: Dict[str, Any]
    finish_reason: Optional[Literal["stop", "length", "content_filter", "tool_calls"]] = None


class ChatCompletionStreamResponse(BaseModel):
    id: str
    object: str = "chat.completion.chunk"
    created: int
    model: str
    choices: List[ChatCompletionStreamChoice]
    system_fingerprint: Optional[str] = None


class ModelInfo(BaseModel):
    id: str
    object: str = "model"
    created: int = Field(default_factory=lambda: int(time.time()))
    owned_by: str = "onnx-inference"
    permission: List[Dict[str, Any]] = []
    root: Optional[str] = None
    parent: Optional[str] = None


class ModelsResponse(BaseModel):
    object: str = "list"
    data: List[ModelInfo]


class ErrorResponse(BaseModel):
    error: Dict[str, Any]


class HealthResponse(BaseModel):
    status: str
    timestamp: int = Field(default_factory=lambda: int(time.time()))
    version: str = "1.0.0"
    model_status: Dict[str, Any] = {}
    cache_status: Dict[str, Any] = {}
    system_info: Dict[str, Any] = {}


# Response models for new OpenAI API endpoints (like /responses)
class ResponseRequest(BaseModel):
    model: str
    input: str
    text: Optional[Dict[str, Any]] = None
    reasoning: Optional[Dict[str, Any]] = None
    tools: Optional[List[Dict[str, Any]]] = None
    store: Optional[bool] = False


class ResponseChoice(BaseModel):
    index: int
    message: Dict[str, Any]
    finish_reason: Optional[str] = None


class ResponseResponse(BaseModel):
    id: str = Field(default_factory=lambda: f"resp-{uuid.uuid4().hex}")
    object: str = "response"
    created: int = Field(default_factory=lambda: int(time.time()))
    model: str
    choices: List[ResponseChoice]
    usage: Usage
    system_fingerprint: Optional[str] = None