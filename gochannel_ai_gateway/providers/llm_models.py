"""
LLM Model Definitions for Multi-Provider Support (2026)
This file contains the latest available models from each provider.
"""

# OpenAI Models (2026)
OPENAI_MODELS = {
    "GPT-5 Family": [
        {"id": "gpt-5", "name": "GPT-5", "description": "Developer-focused model for coding and agents"},
        {"id": "gpt-5.2", "name": "GPT-5.2", "description": "Premium model for complex enterprise knowledge work"},
        {"id": "gpt-5.3", "name": "GPT-5.3", "description": "Advanced reasoning and longer context"},
        {"id": "gpt-5.4", "name": "GPT-5.4", "description": "Latest GPT-5 variant"},
        {"id": "gpt-5-nano", "name": "GPT-5 Nano", "description": "Lightweight, cost-effective ($0.05/1M tokens)"},
        {"id": "gpt-5-instant", "name": "GPT-5 Instant", "description": "Fast inference engine"},
        {"id": "gpt-5-thinking", "name": "GPT-5 Thinking", "description": "Deep reasoning model"},
    ],
    "Reasoning Models": [
        {"id": "o1", "name": "o1", "description": "Advanced reasoning model ($15/1M tokens)"},
        {"id": "o3", "name": "o3", "description": "Next-gen reasoning"},
        {"id": "o4-mini", "name": "o4-mini", "description": "Compact reasoning model"},
    ],
    "GPT-4 Family (Legacy)": [
        {"id": "gpt-4.1", "name": "GPT-4.1", "description": "Retiring Feb 2026"},
        {"id": "gpt-4.1-mini", "name": "GPT-4.1 Mini", "description": "Compact GPT-4.1"},
        {"id": "gpt-4o", "name": "GPT-4o", "description": "Multimodal GPT-4 (retiring Feb 2026)"},
        {"id": "gpt-4-turbo", "name": "GPT-4 Turbo", "description": "Fast GPT-4 variant"},
    ],
    "Open Source": [
        {"id": "gpt-oss", "name": "GPT-OSS", "description": "First fully open-source model (Apache 2.0)"},
    ]
}

# Anthropic Claude Models (2026)
ANTHROPIC_MODELS = {
    "Claude Opus": [
        {"id": "claude-opus-4.6", "name": "Claude Opus 4.6", "description": "Most powerful coding model (1M context)"},
        {"id": "claude-opus-4.5", "name": "Claude Opus 4.5", "description": "Flagship model for agents and coding"},
    ],
    "Claude Sonnet": [
        {"id": "claude-sonnet-4.6", "name": "Claude Sonnet 4.6", "description": "Frontier performance for production"},
        {"id": "claude-sonnet-3.5", "name": "Claude Sonnet 3.5", "description": "Balanced performance and cost"},
    ],
    "Claude Haiku": [
        {"id": "claude-haiku-3.5", "name": "Claude Haiku 3.5", "description": "Fast and cost-effective"},
    ]
}

# Google Gemini Models (2026)
GOOGLE_MODELS = {
    "Gemini 3": [
        {"id": "gemini-3-flash", "name": "Gemini 3 Flash", "description": "Next-gen intelligence at lightning speed"},
        {"id": "gemini-3.1-pro", "name": "Gemini 3.1 Pro", "description": "Premium model (paid users only)"},
    ],
    "Gemini 2.5": [
        {"id": "gemini-2.5-pro", "name": "Gemini 2.5 Pro", "description": "Stable model (retires June 2026)"},
        {"id": "gemini-2.5-flash", "name": "Gemini 2.5 Flash", "description": "Fast variant (retires June 2026)"},
        {"id": "gemini-2.5-flash-lite", "name": "Gemini 2.5 Flash-Lite", "description": "Lightweight (retires July 2026)"},
        {"id": "gemini-2.5-flash-image", "name": "Gemini 2.5 Flash Image", "description": "Image processing specialist"},
    ],
    "Gemini 2.0 (Deprecated)": [
        {"id": "gemini-2.0-flash-001", "name": "Gemini 2.0 Flash", "description": "Deprecated (retires Feb 2026)"},
    ]
}

# OpenRouter - Access to 400+ models
OPENROUTER_INFO = {
    "description": "Unified API gateway providing access to 400+ AI models from multiple providers",
    "note": "OpenRouter provides access to all models from OpenAI, Anthropic, Google, Meta, Mistral, and more through a single API key",
    "popular_models": [
        {"id": "openrouter/anthropic/claude-opus-4.6", "name": "Claude Opus 4.6 (via OpenRouter)"},
        {"id": "openrouter/openai/gpt-5", "name": "GPT-5 (via OpenRouter)"},
        {"id": "openrouter/google/gemini-3-flash", "name": "Gemini 3 Flash (via OpenRouter)"},
        {"id": "openrouter/meta-llama/llama-3-70b", "name": "Llama 3 70B (via OpenRouter)"},
    ],
    "free_models_count": 24,
    "total_models_count": "400+"
}

# Provider metadata
PROVIDER_INFO = {
    "openai": {
        "name": "OpenAI",
        "description": "GPT models and reasoning systems",
        "api_key_format": "sk-proj-...",
        "supports_function_calling": True,
        "supports_streaming": True,
    },
    "anthropic": {
        "name": "Anthropic",
        "description": "Claude models for coding and agents",
        "api_key_format": "sk-ant-...",
        "supports_function_calling": True,
        "supports_streaming": True,
    },
    "google": {
        "name": "Google",
        "description": "Gemini multimodal models",
        "api_key_format": "AIza...",
        "supports_function_calling": True,
        "supports_streaming": True,
    },
    "openrouter": {
        "name": "OpenRouter",
        "description": "Unified gateway to 400+ models",
        "api_key_format": "sk-or-v1-...",
        "supports_function_calling": True,
        "supports_streaming": True,
        "website": "https://openrouter.ai",
    }
}

def get_all_models_by_provider(provider: str) -> list:
    """Get all models for a specific provider."""
    if provider == "openai":
        models = []
        for category, model_list in OPENAI_MODELS.items():
            models.extend(model_list)
        return models
    elif provider == "anthropic":
        models = []
        for category, model_list in ANTHROPIC_MODELS.items():
            models.extend(model_list)
        return models
    elif provider == "google":
        models = []
        for category, model_list in GOOGLE_MODELS.items():
            models.extend(model_list)
        return models
    elif provider == "openrouter":
        return OPENROUTER_INFO["popular_models"]
    return []

def get_provider_info(provider: str) -> dict:
    """Get metadata about a provider."""
    return PROVIDER_INFO.get(provider, {})
