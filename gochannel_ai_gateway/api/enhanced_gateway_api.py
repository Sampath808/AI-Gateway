"""
Enhanced Gateway API with Tool Support
Provides endpoints for chatbot backend to use multi-provider LLMs with function calling.
"""

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

from ..core.enhanced_gateway_engine import execute_enhanced
from ..core.exception_handler import GatewayException
from ..providers.llm_models import get_all_models_by_provider, get_provider_info, PROVIDER_INFO

router = APIRouter(prefix="/v2", tags=["Enhanced Gateway"])


class Message(BaseModel):
    role: str = Field(..., description="Message role: 'system', 'user', or 'assistant'")
    content: str = Field(..., description="Message content")


class Tool(BaseModel):
    """Tool definition in OpenAI format"""
    type: str = Field(default="function", description="Tool type (always 'function')")
    function: Dict[str, Any] = Field(..., description="Function definition with name, description, and parameters")


class EnhancedChatRequest(BaseModel):
    tenant_id: str = Field(..., description="Tenant identifier")
    channel_chatbot_id: str = Field(..., description="Channel/chatbot identifier")
    provider: str = Field(..., description="LLM provider: openai, anthropic, google, openrouter")
    model: str = Field(..., description="Model name (e.g., gpt-5, claude-opus-4.6, gemini-3-flash)")
    messages: List[Message] = Field(..., description="Conversation messages")
    tools: Optional[List[Tool]] = Field(None, description="Optional tool definitions for function calling")
    system_prompt: Optional[str] = Field(None, description="Optional system prompt")
    temperature: float = Field(0.7, ge=0.0, le=2.0, description="Sampling temperature")
    max_tokens: int = Field(256, ge=1, le=32000, description="Maximum tokens to generate")
    top_p: float = Field(0.9, ge=0.0, le=1.0, description="Top-p sampling parameter")
    provider_api_key: Optional[str] = Field(None, description="Optional provider-specific API key")


class EnhancedChatResponse(BaseModel):
    response: str = Field(..., description="Generated response text")
    tool_calls: Optional[List[Dict[str, Any]]] = Field(None, description="Tool calls if any were made")
    model: str = Field(..., description="Model used for generation")
    usage: Dict[str, Any] = Field(..., description="Token usage statistics")
    latency: int = Field(..., description="Response latency in milliseconds")
    cost: float = Field(..., description="Estimated cost in USD")
    cached: bool = Field(..., description="Whether response was served from cache")


class ModelsResponse(BaseModel):
    provider: str
    models: List[Dict[str, str]]
    provider_info: Dict[str, Any]


@router.post("/chat", response_model=EnhancedChatResponse)
async def enhanced_chat_endpoint(
    request: EnhancedChatRequest,
    x_api_key: Optional[str] = Header(None, description="Gateway API key")
):
    """
    Enhanced chat endpoint with multi-provider support and function calling.
    
    This endpoint provides:
    - Multi-provider LLM support (OpenAI, Anthropic, Google, OpenRouter)
    - Function/tool calling support
    - Semantic caching
    - Cost tracking and budget management
    - Request logging and observability
    
    Example request:
    ```json
    {
        "tenant_id": "tenant-123",
        "channel_chatbot_id": "chatbot-456",
        "provider": "openai",
        "model": "gpt-5",
        "messages": [
            {"role": "user", "content": "What's the weather in NYC?"}
        ],
        "tools": [
            {
                "type": "function",
                "function": {
                    "name": "get_weather",
                    "description": "Get weather for a location",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "location": {"type": "string"}
                        },
                        "required": ["location"]
                    }
                }
            }
        ],
        "temperature": 0.7,
        "max_tokens": 500
    }
    ```
    """
    if not x_api_key:
        raise HTTPException(status_code=401, detail="X-API-KEY header missing")
        
    try:
        # Convert Pydantic models to dicts
        messages_dict = [{"role": msg.role, "content": msg.content} for msg in request.messages]
        tools_dict = None
        if request.tools:
            tools_dict = [tool.dict() for tool in request.tools]
        
        result = execute_enhanced(
            api_key=x_api_key,
            tenant_id=request.tenant_id,
            channel_chatbot_id=request.channel_chatbot_id,
            provider=request.provider,
            model=request.model,
            messages=messages_dict,
            tools=tools_dict,
            system_prompt=request.system_prompt,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            top_p=request.top_p,
            provider_api_key=request.provider_api_key
        )
        
        return EnhancedChatResponse(**result)
        
    except GatewayException as e:
        raise HTTPException(status_code=400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/models/{provider}", response_model=ModelsResponse)
async def get_models_by_provider(provider: str):
    """
    Get available models for a specific provider.
    
    Supported providers:
    - openai: GPT-5, GPT-4, o1, o3, o4-mini models
    - anthropic: Claude Opus, Sonnet, Haiku models
    - google: Gemini 3, Gemini 2.5 models
    - openrouter: Access to 400+ models from multiple providers
    """
    provider_lower = provider.lower()
    
    if provider_lower not in PROVIDER_INFO:
        raise HTTPException(
            status_code=404,
            detail=f"Provider '{provider}' not found. Supported: {list(PROVIDER_INFO.keys())}"
        )
    
    models = get_all_models_by_provider(provider_lower)
    provider_info = get_provider_info(provider_lower)
    
    return ModelsResponse(
        provider=provider_lower,
        models=models,
        provider_info=provider_info
    )


@router.get("/providers")
async def get_all_providers():
    """
    Get information about all supported providers.
    """
    return {
        "providers": PROVIDER_INFO,
        "total_providers": len(PROVIDER_INFO)
    }


@router.post("/chat/simple")
async def simple_chat_endpoint(
    tenant_id: str,
    channel_chatbot_id: str,
    provider: str,
    model: str,
    prompt: str,
    system_prompt: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 256,
    x_api_key: Optional[str] = Header(None)
):
    """
    Simplified chat endpoint for basic text generation without tools.
    
    Example:
    ```
    POST /v2/chat/simple
    X-API-KEY: your-gateway-key
    
    {
        "tenant_id": "tenant-123",
        "channel_chatbot_id": "chatbot-456",
        "provider": "openai",
        "model": "gpt-5",
        "prompt": "Explain quantum computing in simple terms",
        "temperature": 0.7,
        "max_tokens": 500
    }
    ```
    """
    if not x_api_key:
        raise HTTPException(status_code=401, detail="X-API-KEY header missing")
    
    try:
        messages = [{"role": "user", "content": prompt}]
        
        result = execute_enhanced(
            api_key=x_api_key,
            tenant_id=tenant_id,
            channel_chatbot_id=channel_chatbot_id,
            provider=provider,
            model=model,
            messages=messages,
            tools=None,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        return result
        
    except GatewayException as e:
        raise HTTPException(status_code=400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
