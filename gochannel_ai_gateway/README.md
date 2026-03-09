# GoChannel AI Gateway

Production-grade AI Gateway for multi-provider LLM routing with caching, cost tracking, and tool support.

## 🚀 Features

- **Multi-Provider Support**: OpenAI, Anthropic, Google, OpenRouter (400+ models)
- **Tool/Function Calling**: Full support across all providers
- **Semantic Caching**: Redis-based caching for identical requests
- **Cost Tracking**: Automatic token usage and cost calculation
- **Budget Management**: Per-tenant/channel spending limits
- **Circuit Breaker**: Automatic fallback to alternative providers
- **Observability**: Comprehensive logging, metrics, and tracing
- **API Key Management**: Secure authentication and authorization
- **Streaming Support**: Real-time response streaming

## 📋 Requirements

- Python 3.8+
- Redis (for caching)
- SQLite (for metadata)

## 🔧 Installation

```bash
# Clone or navigate to the gateway directory
cd gochannel_ai_gateway

# Install dependencies
pip install -r requirements.txt

# Initialize database
python db_init.py

# Start the gateway
python -m gochannel_ai_gateway.main
```

Gateway will be available at `http://localhost:8000`

## ⚙️ Configuration

Create a `.env` file:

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

## 📚 API Documentation

### Interactive Docs
Visit `http://localhost:8000/docs` for interactive API documentation (Swagger UI)

### Quick Examples

#### Simple Chat
```bash
curl -X POST http://localhost:8000/v2/chat/simple \
  -H "X-API-KEY: your-gateway-key" \
  -H "Content-Type: application/json" \
  -d '{
    "tenant_id": "tenant-123",
    "channel_chatbot_id": "chatbot-456",
    "provider": "openai",
    "model": "gpt-5",
    "prompt": "Hello, how are you?",
    "temperature": 0.7,
    "max_tokens": 256
  }'
```

#### Chat with Tools
```bash
curl -X POST http://localhost:8000/v2/chat \
  -H "X-API-KEY: your-gateway-key" \
  -H "Content-Type: application/json" \
  -d '{
    "tenant_id": "tenant-123",
    "channel_chatbot_id": "chatbot-456",
    "provider": "openai",
    "model": "gpt-5",
    "messages": [
      {"role": "user", "content": "What is the weather in NYC?"}
    ],
    "tools": [
      {
        "type": "function",
        "function": {
          "name": "get_weather",
          "description": "Get current weather",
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
  }'
```

#### Get Available Models
```bash
curl http://localhost:8000/v2/models/openai
```

## 🐍 Python Client

```python
from middleware.ai_gateway_client import get_gateway_client

# Initialize client
gateway = get_gateway_client(
    base_url="http://localhost:8000",
    api_key="your-gateway-api-key"
)

# Simple chat
result = gateway.chat_simple(
    tenant_id="tenant-123",
    channel_chatbot_id="chatbot-456",
    provider="openai",
    model="gpt-5",
    prompt="Explain quantum computing",
    temperature=0.7,
    max_tokens=500
)

print(f"Response: {result['response']}")
print(f"Cost: ${result['cost']:.4f}")
print(f"Cached: {result['cached']}")
```

## 🎯 Supported Providers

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
- 24 free models available

## 💰 Cost Tracking

Every request returns detailed cost information:

```json
{
  "response": "...",
  "usage": {
    "prompt_tokens": 150,
    "completion_tokens": 50,
    "total_tokens": 200
  },
  "cost": 0.0025,
  "latency": 1250,
  "cached": false
}
```

## 🗄️ Caching

Automatic semantic caching:
- **Cache Key**: messages + model + system_prompt
- **TTL**: 1 hour (configurable)
- **Storage**: Redis + SQLite
- **Benefit**: Zero cost and latency for cached responses

## 📊 Monitoring

### Health Check
```bash
curl http://localhost:8000/health
```

### Usage Statistics
```bash
curl http://localhost:8000/management/usage/{tenant_id}/{channel_id}
```

### Metrics
- Request count per tenant/model
- Average latency per model
- Token usage per tenant
- Error rates per provider
- Cache hit rates

## 🔒 Security

- API key authentication via `X-API-KEY` header
- Per-tenant API key validation
- Budget limits to prevent cost overruns
- Request logging for audit trails

## 📖 Documentation

- **[INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md)** - Complete integration guide
- **[SUMMARY.md](SUMMARY.md)** - Architecture and quick start
- **[API Docs](http://localhost:8000/docs)** - Interactive API documentation

## 🏗️ Architecture

```
Chatbot Backend → AI Gateway → LLM Providers
                      ↓
                  Features:
                  - Caching
                  - Cost Tracking
                  - Observability
                  - Circuit Breaker
```

## 🚦 Getting Started

1. **Install**: `pip install -r requirements.txt`
2. **Configure**: Create `.env` file with API keys
3. **Initialize**: `python db_init.py`
4. **Start**: `python -m gochannel_ai_gateway.main`
5. **Test**: `curl http://localhost:8000/health`
6. **Integrate**: Use Python client in your application

## 🤝 Integration

See `INTEGRATION_GUIDE.md` for detailed integration instructions with your chatbot backend.

Example integration:
```python
from middleware.ai_gateway_client import get_gateway_client

gateway = get_gateway_client("http://localhost:8000", "your-api-key")
result = gateway.chat(...)
```

## 📝 License

[Your License Here]

## 🆘 Support

- **Documentation**: See `INTEGRATION_GUIDE.md`
- **API Docs**: Visit `http://localhost:8000/docs`
- **Issues**: Check logs and trace IDs for debugging

## 🎉 What's New in v2.0

- ✅ Multi-provider LLM adapters
- ✅ Tool/function calling support
- ✅ Enhanced API endpoints (`/v2/*`)
- ✅ Python client library
- ✅ Comprehensive documentation
- ✅ Cost optimization with caching
- ✅ Budget management
- ✅ Improved observability
