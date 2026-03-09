# AI Gateway Integration Guide

## Overview

The AI Gateway provides a unified interface for multiple LLM providers with built-in caching, cost tracking, and tool/function calling support.

## Architecture

```
Chatbot Backend → AI Gateway → LLM Providers (OpenAI, Anthropic, Google, OpenRouter)
                      ↓
                  Features:
                  - Semantic Caching (Redis)
                  - Cost Tracking
                  - Budget Management
                  - Request Logging
                  - Circuit Breaker
                  - Observability
```

## Features

### ✅ What AI Gateway Provides:
- **Multi-provider support**: OpenAI, Anthropic, Google, OpenRouter
- **Tool/function calling**: Full support for all providers
- **Semantic caching**: Redis-based caching for identical requests
- **Cost tracking**: Automatic token usage and cost calculation
- **Budget management**: Per-tenant/channel budget limits
- **Circuit breaker**: Automatic fallback to alternative providers
- **Observability**: Logging, metrics, and distributed tracing
- **API key management**: Secure authentication and authorization

### ❌ What Chatbot Backend Still Handles:
- **RAG/Vector stores**: ChromaDB, document retrieval
- **Conversation memory**: Chat history, context management
- **Guardrails**: Content filtering, jailbreak detection, security
- **Prompt templates**: System prompts, prompt engineering
- **Agent orchestration**: Multi-step reasoning, tool execution
- **External APIs**: Weather, IMDB, custom integrations

## Setup

### 1. Install Dependencies

```bash
cd gochannel_ai_gateway
pip install -r requirements.txt
```

### 2. Configure Environment

Create `.env` file:

```env
# Gateway Settings
GATEWAY_HOST=0.0.0.0
GATEWAY_PORT=8000

# Database
DATABASE_PATH=gochannel_gateway.db

# Redis Cache
REDIS_HOST=localhost
REDIS_PORT=6379

# Provider API Keys (optional - can be passed per-request)
OPENAI_API_KEY=sk-proj-...
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=AIza...
OPENROUTER_API_KEY=sk-or-v1-...
```

### 3. Initialize Database

```bash
python -m gochannel_ai_gateway.db_init
```

### 4. Start Gateway

```bash
python -m gochannel_ai_gateway.main
```

Gateway will be available at `http://localhost:8000`

## API Usage

### Endpoint: `/v2/chat` (Enhanced with Tools)

```python
import requests

response = requests.post(
    "http://localhost:8000/v2/chat",
    headers={"X-API-KEY": "your-gateway-api-key"},
    json={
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
                    "description": "Get current weather for a location",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "location": {"type": "string", "description": "City name"}
                        },
                        "required": ["location"]
                    }
                }
            }
        ],
        "system_prompt": "You are a helpful weather assistant.",
        "temperature": 0.7,
        "max_tokens": 500
    }
)

result = response.json()
print(f"Response: {result['response']}")
print(f"Tool calls: {result.get('tool_calls')}")
print(f"Cost: ${result['cost']:.4f}")
print(f"Cached: {result['cached']}")
```

### Endpoint: `/v2/chat/simple` (No Tools)

```python
response = requests.post(
    "http://localhost:8000/v2/chat/simple",
    headers={"X-API-KEY": "your-gateway-api-key"},
    params={
        "tenant_id": "tenant-123",
        "channel_chatbot_id": "chatbot-456",
        "provider": "anthropic",
        "model": "claude-opus-4.6",
        "prompt": "Explain quantum computing",
        "temperature": 0.7,
        "max_tokens": 500
    }
)
```

## Python Client Integration

### Using the Client Library

```python
from middleware.ai_gateway_client import get_gateway_client, GatewayConfig

# Initialize client
config = GatewayConfig(
    base_url="http://localhost:8000",
    api_key="your-gateway-api-key"
)
gateway = get_gateway_client(config.base_url, config.api_key)

# Simple chat
result = gateway.chat_simple(
    tenant_id="tenant-123",
    channel_chatbot_id="chatbot-456",
    provider="openai",
    model="gpt-5",
    prompt="Hello, how are you?",
    temperature=0.7,
    max_tokens=256
)

# Chat with tools
result = gateway.chat(
    tenant_id="tenant-123",
    channel_chatbot_id="chatbot-456",
    provider="openai",
    model="gpt-5",
    messages=[
        {"role": "user", "content": "What's the weather?"}
    ],
    tools=[
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "Get weather",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "location": {"type": "string"}
                    }
                }
            }
        }
    ],
    temperature=0.7,
    max_tokens=500
)

# Check if tool was called
if result.get("tool_calls"):
    for tool_call in result["tool_calls"]:
        print(f"Tool: {tool_call['function']['name']}")
        print(f"Args: {tool_call['function']['arguments']}")
```

## Integration with Existing Chatbot

### Example: Modify `chroma_db.py`

```python
from middleware.ai_gateway_client import get_gateway_client

# In your retrieve_data_playground function:
def retrieve_data_playground(tenant_id, collection_name, file_uuid, prompt, ...):
    # ... existing RAG logic to get context ...
    
    # Get guardrails config
    guardrails = get_guardrails_config(tenant_id, collection_name)
    
    # Build messages with context
    messages = [
        {"role": "user", "content": f"Context: {context}\n\nQuestion: {prompt}"}
    ]
    
    # Get LLM config from guardrails
    provider = guardrails.get("LLMProvider", "openai")
    model = guardrails.get("LLMModel", "gpt-5")
    api_key = decrypt_data(guardrails.get("LLMApiKey"), tenant_id)
    
    # Call AI Gateway
    gateway = get_gateway_client(
        base_url="http://localhost:8000",
        api_key="your-gateway-api-key"
    )
    
    result = gateway.chat(
        tenant_id=tenant_id,
        channel_chatbot_id=collection_name,
        provider=provider,
        model=model,
        messages=messages,
        system_prompt=guardrails.get("Prompt_context", ""),
        temperature=guardrails.get("Temperature", 0.7),
        max_tokens=guardrails.get("MaxTokens", 256),
        provider_api_key=api_key  # Use tenant's API key
    )
    
    return {
        "content": result["response"],
        "usage": result["usage"],
        "cost": result["cost"],
        "cached": result["cached"]
    }
```

## Supported Providers & Models

### OpenAI
- GPT-5 family: `gpt-5`, `gpt-5.2`, `gpt-5.3`, `gpt-5-nano`
- Reasoning: `o1`, `o3`, `o4-mini`
- Legacy: `gpt-4.1`, `gpt-4o`, `gpt-4-turbo`

### Anthropic
- Claude Opus: `claude-opus-4.6`, `claude-opus-4.5`
- Claude Sonnet: `claude-sonnet-4.6`, `claude-sonnet-3.5`
- Claude Haiku: `claude-haiku-3.5`

### Google
- Gemini 3: `gemini-3-flash`, `gemini-3.1-pro`
- Gemini 2.5: `gemini-2.5-pro`, `gemini-2.5-flash`

### OpenRouter
- Access to 400+ models from all providers
- Format: `openrouter/provider/model-name`

## Cost Tracking

The gateway automatically tracks:
- Prompt tokens
- Completion tokens
- Total tokens
- Estimated cost (USD)

Access via management API:
```bash
GET /management/usage/{tenant_id}/{channel_chatbot_id}
```

## Caching

Semantic caching is automatic:
- Identical requests return cached responses
- Cache TTL: 1 hour (configurable)
- Cached responses have zero cost and latency
- Cache key includes: messages + model + system_prompt

## Budget Management

Set monthly budgets per tenant/channel:
```python
POST /management/budget
{
    "tenant_id": "tenant-123",
    "channel_chatbot_id": "chatbot-456",
    "monthly_limit": 100.00  # USD
}
```

Requests exceeding budget are automatically rejected.

## Monitoring

### Health Check
```bash
GET /health
```

### Metrics
- Request count per tenant/model
- Average latency per model
- Token usage per tenant
- Error rates per provider

### Logs
All requests are logged with:
- Request ID
- Trace ID
- Tenant/channel info
- Model used
- Latency
- Cost
- Cache hit/miss

## Best Practices

1. **Use caching**: Identical requests are free
2. **Set budgets**: Prevent cost overruns
3. **Monitor usage**: Track costs per tenant
4. **Handle tool calls**: Execute tools in your backend
5. **Fallback providers**: Configure circuit breaker fallbacks
6. **Per-tenant API keys**: Pass `provider_api_key` for tenant-specific keys

## Troubleshooting

### Gateway not starting
- Check Redis is running: `redis-cli ping`
- Verify database exists: `python -m gochannel_ai_gateway.db_init`

### Authentication errors
- Verify X-API-KEY header is set
- Check API key exists in database

### Provider errors
- Verify provider API keys in config
- Check provider status pages
- Review circuit breaker status

## Next Steps

1. Start the gateway: `python -m gochannel_ai_gateway.main`
2. Create API keys in database
3. Update chatbot backend to use gateway client
4. Monitor costs and usage
5. Configure budgets and alerts
