"""
Enhanced Gateway Engine with Tool Support
Integrates LLM adapters for multi-provider support with function calling.
"""

import time
import uuid
from typing import Dict, Any, List, Optional

from ..providers.llm_adapters import get_adapter
from ..security.auth import validate_api_key
from ..cache.semantic_cache import semantic_cache
from ..billing.cost_tracker import calculate_cost
from ..billing.budget_manager import check_budget_limit
from ..db.usage_repository import log_request, log_usage
from ..observability.logger import logger
from ..observability.metrics import record_request, record_latency, record_tokens, record_error
from ..observability.tracing import traced, start_trace
from ..core.exception_handler import GatewayException, ProviderUnavailableError


def get_provider_from_model(model: str) -> str:
    """Extract provider name from model string."""
    # Handle format: "provider/model-name" or just "model-name"
    if "/" in model:
        return model.split("/")[0].lower()
    
    # Infer provider from model name
    model_lower = model.lower()
    if "gpt" in model_lower or "o1" in model_lower or "o3" in model_lower or "o4" in model_lower:
        return "openai"
    elif "claude" in model_lower:
        return "anthropic"
    elif "gemini" in model_lower:
        return "google"
    else:
        return "openai"  # Default to OpenAI


@traced("enhanced_gateway_execute")
def execute_enhanced(
    api_key: str,
    tenant_id: str,
    channel_chatbot_id: str,
    provider: str,
    model: str,
    messages: List[Dict[str, str]],
    tools: Optional[List[Dict[str, Any]]] = None,
    system_prompt: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 256,
    top_p: float = 0.9,
    provider_api_key: Optional[str] = None
) -> Dict[str, Any]:
    """
    Enhanced execution with tool support and multi-provider adapters.
    
    Args:
        api_key: Gateway API key for authentication
        tenant_id: Tenant identifier
        channel_chatbot_id: Channel/chatbot identifier
        provider: LLM provider (openai, anthropic, google, openrouter)
        model: Model name
        messages: List of message dicts with 'role' and 'content'
        tools: Optional list of tool definitions (OpenAI format)
        system_prompt: Optional system prompt
        temperature: Sampling temperature
        max_tokens: Maximum tokens to generate
        top_p: Top-p sampling parameter
        provider_api_key: Optional provider-specific API key (overrides config)
        
    Returns:
        Dict with response, usage, cost, and caching info
    """
    trace_id = start_trace("execute_enhanced")
    request_id = str(uuid.uuid4())
    
    logger.info("Starting enhanced LLM request", extra={
        "event": "llm_request_start",
        "tenant_id": tenant_id,
        "channel_chatbot_id": channel_chatbot_id,
        "provider": provider,
        "model": model,
        "has_tools": tools is not None,
        "trace_id": trace_id
    })

    try:
        # 1. Validate Tenant & API Key
        validated_tenant_id, validated_chatbot_id = validate_api_key(api_key)
        if validated_tenant_id != tenant_id or validated_chatbot_id != channel_chatbot_id:
            raise GatewayException("Tenant/Chatbot ID mismatch with API key", "AuthenticationError")
            
        # 2. Check Budget
        if not check_budget_limit(tenant_id, channel_chatbot_id):
            raise GatewayException("Budget limit exceeded", "RateLimitError")

        # 3. Cache Lookup (only for non-tool requests)
        cache_key = f"{str(messages)}_{model}_{system_prompt}"
        if not tools:
            cached_response = semantic_cache.get(cache_key, model)
            if cached_response:
                logger.info("Cache hit", extra={
                    "tenant_id": tenant_id,
                    "channel_chatbot_id": channel_chatbot_id,
                    "model": model,
                    "trace_id": trace_id
                })
                log_request(request_id, tenant_id, channel_chatbot_id, model, cache_key, cached=True, trace_id=trace_id)
                record_request(tenant_id, channel_chatbot_id, model)
                return {
                    "response": cached_response.get("content", ""),
                    "tool_calls": cached_response.get("tool_calls"),
                    "model": model,
                    "usage": cached_response.get("usage", {}),
                    "latency": 0,
                    "cost": 0.0,
                    "cached": True
                }

        # 4. Get Provider API Key
        if not provider_api_key:
            # Get from config/database based on tenant
            from ..config.settings import settings
            provider_api_key = getattr(settings, f"{provider.upper()}_API_KEY", None)
            
            if not provider_api_key:
                raise GatewayException(f"API key not configured for provider: {provider}", "ConfigurationError")

        # 5. Create Adapter
        adapter = get_adapter(
            provider=provider,
            api_key=provider_api_key,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            top_p=top_p
        )

        # 6. Execute LLM
        log_request(request_id, tenant_id, channel_chatbot_id, model, cache_key, cached=False, trace_id=trace_id)
        record_request(tenant_id, channel_chatbot_id, model)
        
        start = time.time()
        
        if tools and adapter.supports_tools():
            result = adapter.generate_with_tools(messages, tools=tools, system_prompt=system_prompt)
        else:
            result = adapter.generate_simple(messages, system_prompt=system_prompt)
        
        latency_ms = int((time.time() - start) * 1000)
        record_latency(tenant_id, model, latency_ms)

        # 7. Calculate Usage & Cost
        usage = result.get("usage", {})
        prompt_tokens = usage.get("prompt_tokens", 0)
        completion_tokens = usage.get("completion_tokens", 0)
        total_tokens = usage.get("total_tokens", 0)
        
        record_tokens(tenant_id, channel_chatbot_id, model, total_tokens)
        cost = calculate_cost(model, prompt_tokens, completion_tokens)

        # 8. Log Usage & Cache
        log_usage(request_id, tenant_id, channel_chatbot_id, model, prompt_tokens, completion_tokens, total_tokens, latency_ms, cost)
        
        # Only cache successful non-tool responses
        if not tools:
            semantic_cache.set(cache_key, model, result)
        
        logger.info("Enhanced LLM request successful", extra={
            "event": "llm_request_success",
            "tenant_id": tenant_id,
            "channel_chatbot_id": channel_chatbot_id,
            "provider": provider,
            "model": model,
            "latency": latency_ms,
            "cost": cost,
            "has_tool_calls": "tool_calls" in result,
            "trace_id": trace_id
        })

        return {
            "response": result.get("content", ""),
            "tool_calls": result.get("tool_calls"),
            "model": result.get("model", model),
            "usage": usage,
            "latency": latency_ms,
            "cost": cost,
            "cached": False
        }
        
    except Exception as e:
        record_error(tenant_id, channel_chatbot_id, model, type(e).__name__)
        logger.error(f"Error executing enhanced LLM request: {str(e)}", extra={
            "event": "llm_request_error",
            "tenant_id": tenant_id,
            "channel_chatbot_id": channel_chatbot_id,
            "provider": provider,
            "model": model,
            "trace_id": trace_id,
            "error": str(e)
        })
        raise
