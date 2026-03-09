import time
import uuid
import json
from typing import Dict, Any, List, Generator

from ..router.model_router import model_router
from ..security.auth import validate_api_key
from ..billing.cost_tracker import calculate_cost
from ..billing.budget_manager import check_budget_limit
from ..db.usage_repository import log_request, log_usage, log_stream_event
from ..observability.logger import logger
from ..observability.metrics import record_request, record_latency, record_tokens, record_error
from ..observability.tracing import traced, start_trace
from ..core.exception_handler import GatewayException

@traced("gateway_stream")
def stream_execute(api_key: str, tenant_id: str, channel_chatbot_id: str, model: str, messages: List[Dict[str, str]]) -> Generator[str, None, None]:
    trace_id = start_trace("stream_execute_llm")
    request_id = str(uuid.uuid4())
    
    logger.info("Starting LLM stream", extra={
        "event": "llm_stream_start",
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
        
        # 3. Route Provider
        provider = model_router.route(model)

        # 5. Execute LLM Stream
        log_request(request_id, tenant_id, channel_chatbot_id, model, prompt_str, cached=False, trace_id=trace_id)
        record_request(tenant_id, channel_chatbot_id, model)
        
        start_time = time.time()
        token_count = 0
        total_latency_ms = 0

        # 5. Stream Tokens
        stream_generator = provider.stream(messages, model)
        
        for chunk in stream_generator:
            chunk_time = time.time()
            chunk_latency = int((chunk_time - start_time) * 1000)
            token = chunk.get("token", "")
            
            if token:
                token_count += 1
                log_stream_event(request_id, token_count, token, chunk_latency)
                yield f"data: {json.dumps({'token': token})}\n\n"

            if chunk.get("finished", False):
                total_latency_ms = int((time.time() - start_time) * 1000)
                usage = chunk.get("usage")
                
                # If provider didn't return usage, estimate it
                if not usage:
                    estimated_prompt_tokens = len(prompt_str) // 4  # rough estimate
                    usage = {
                        "prompt_tokens": estimated_prompt_tokens,
                        "completion_tokens": token_count,
                        "total_tokens": estimated_prompt_tokens + token_count
                    }
                
                cost = calculate_cost(model, usage["prompt_tokens"], usage["completion_tokens"])
                
                # Log Usage details to DB
                log_usage(request_id, tenant_id, channel_chatbot_id, model, usage["prompt_tokens"], usage["completion_tokens"], usage["total_tokens"], total_latency_ms, cost)
                
                record_latency(tenant_id, channel_chatbot_id, model, total_latency_ms)
                record_tokens(tenant_id, channel_chatbot_id, model, usage["total_tokens"])
                
                logger.info("LLM stream successful", extra={
                    "event": "llm_stream_success",
                    "tenant_id": tenant_id,
                    "channel_chatbot_id": channel_chatbot_id,
                    "model": model,
                    "latency": total_latency_ms,
                    "cost": cost,
                    "trace_id": trace_id
                })
                
                # Yield final metrics object
                final_event = {
                    "total_tokens": usage["total_tokens"],
                    "latency": total_latency_ms,
                    "cost": cost
                }
                yield f"data: {json.dumps(final_event)}\n\n"
                break
                
    except Exception as e:
        record_error(tenant_id, model, type(e).__name__)
        logger.error("LLM stream failed", extra={
            "event": "llm_stream_failed",
            "tenant_id": tenant_id,
            "model": model,
            "error_type": type(e).__name__,
            "error_message": str(e),
            "trace_id": trace_id
        })
        yield f"data: {json.dumps({'error': str(e)})}\n\n"
