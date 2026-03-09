import time
import uuid
from typing import Dict, Any, List

from ..router.model_router import model_router
from ..security.auth import validate_api_key
from ..cache.semantic_cache import semantic_cache
from ..billing.cost_tracker import calculate_cost
from ..billing.budget_manager import check_budget_limit
from ..db.usage_repository import log_request, log_usage
from ..observability.logger import logger
from ..observability.metrics import record_request, record_latency, record_tokens, record_error
from ..observability.tracing import traced, start_trace
from ..core.exception_handler import GatewayException, ProviderUnavailableError

@traced("gateway_execute")
def execute(api_key: str, tenant_id: str, channel_chatbot_id: str, model: str, messages: List[Dict[str, str]]) -> Dict[str, Any]:
    trace_id = start_trace("execute_llm")
    request_id = str(uuid.uuid4())
    
    logger.info("Starting LLM request", extra={
        "event": "llm_request_start",
        "tenant_id": tenant_id,
        "channel_chatbot_id": channel_chatbot_id,
        "model": model,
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

        prompt_str = str(messages)
        
        # 3. Cache Lookup
        cached_response = semantic_cache.get(prompt_str, model)
        if cached_response:
            logger.info("Cache hit", extra={"tenant_id": tenant_id, "channel_chatbot_id": channel_chatbot_id, "model": model, "trace_id": trace_id})
            log_request(request_id, tenant_id, channel_chatbot_id, model, prompt_str, cached=True, trace_id=trace_id)
            record_request(tenant_id, channel_chatbot_id, model)
            return {
                "response": cached_response["content"],
                "model": model,
                "tokens": cached_response["tokens"],
                "latency": 0,
                "cost": 0.0,
                "cached": True
            }

        # 4. Route Provider
        provider = model_router.route(model)

        # 5. Execute LLM
        log_request(request_id, tenant_id, channel_chatbot_id, model, prompt_str, cached=False, trace_id=trace_id)
        record_request(tenant_id, channel_chatbot_id, model)
        
        start = time.time()
        response = provider.chat(messages, model)
        latency_ms = int((time.time() - start) * 1000)
        
        record_latency(tenant_id, model, latency_ms)

        # 6. Calculate Usage & Cost
        usage = response.get("usage", {})
        prompt_tokens = usage.get("prompt_tokens", 0)
        completion_tokens = usage.get("completion_tokens", 0)
        total_tokens = usage.get("total_tokens", response.get("tokens", 0))
        
        record_tokens(tenant_id, channel_chatbot_id, model, total_tokens)
        cost = calculate_cost(model, prompt_tokens, completion_tokens)

        # 7. Log Usage & Cache
        log_usage(request_id, tenant_id, channel_chatbot_id, model, prompt_tokens, completion_tokens, total_tokens, latency_ms, cost)
        
        # Only cache successful responses
        semantic_cache.set(prompt_str, model, response)
        
        logger.info("LLM request successful", extra={
            "event": "llm_request_success",
            "tenant_id": tenant_id,
            "channel_chatbot_id": channel_chatbot_id,
            "model": model,
            "latency": latency_ms,
            "cost": cost,
            "trace_id": trace_id
        })

        return {
            "response": response["content"],
            "model": model,
            "tokens": total_tokens,
            "latency": latency_ms,
            "cost": cost,
            "cached": False
        }
        
    except Exception as e:
        record_error(tenant_id, channel_chatbot_id, model, type(e).__name__)
        logger.error(f"Error executing LLM request: {str(e)}", extra={
            "event": "llm_request_error",
            "tenant_id": tenant_id,
            "channel_chatbot_id": channel_chatbot_id,
            "model": model,
            "trace_id": trace_id,
            "error": str(e)
        })
        raise
