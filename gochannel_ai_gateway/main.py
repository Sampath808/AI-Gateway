from fastapi import FastAPI
import uvicorn
from .api.gateway_api import router as gateway_router
from .api.management_api import router as management_router
from .api.enhanced_gateway_api import router as enhanced_router

app = FastAPI(
    title="GoChannel AI Gateway",
    description="Production-grade AI Gateway for LLM routing, scaling, and cost tracking with multi-provider support",
    version="2.0.0"
)

app.include_router(gateway_router)
app.include_router(management_router, prefix="/management")
app.include_router(enhanced_router)  # Enhanced API with tool support

@app.get("/health")
def health_check():
    return {"status": "ok", "version": "2.0.0"}

@app.get("/")
def root():
    return {
        "service": "GoChannel AI Gateway",
        "version": "2.0.0",
        "features": [
            "Multi-provider LLM support (OpenAI, Anthropic, Google, OpenRouter)",
            "Function/tool calling support",
            "Semantic caching with Redis",
            "Cost tracking and budget management",
            "Circuit breaker and fallback routing",
            "Request logging and observability",
            "Streaming support"
        ],
        "endpoints": {
            "v1": {
                "/ai/chat": "Basic chat endpoint (legacy)",
                "/ai/stream": "Streaming chat endpoint (legacy)"
            },
            "v2": {
                "/v2/chat": "Enhanced chat with tool support",
                "/v2/chat/simple": "Simple text generation",
                "/v2/models/{provider}": "Get models by provider",
                "/v2/providers": "List all providers"
            },
            "management": {
                "/management/*": "Admin and management endpoints"
            }
        }
    }

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
