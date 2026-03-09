from typing import Type
from ..providers.base_provider import BaseProvider
from ..providers.openai_provider import OpenAIProvider
from ..providers.anthropic_provider import AnthropicProvider
from ..providers.gemini_provider import GeminiProvider
from ..core.exception_handler import ProviderUnavailableError
from ..core.circuit_breaker import circuit_breaker
from ..observability.logger import logger

class ModelRouter:
    def __init__(self):
        self.providers = {
            "openai": OpenAIProvider(),
            "anthropic": AnthropicProvider(),
            "gemini": GeminiProvider()
        }
        
        self.fallbacks = {
            "openai/gpt-4o": "anthropic/claude-3-sonnet",
            "anthropic/claude-3-sonnet": "gemini/gemini-pro"
        }

    def get_provider_name(self, model: str) -> str:
        return model.split("/")[0]

    def route(self, model: str) -> BaseProvider:
        provider_name = self.get_provider_name(model)
        
        if provider_name not in self.providers:
            raise ValueError(f"Unknown provider: {provider_name} for model {model}")
            
        if circuit_breaker.is_open(provider_name):
            logger.warning("Circuit breaker is open", extra={"provider": provider_name, "model": model})
            fallback_model = self.fallbacks.get(model)
            if fallback_model:
                logger.info("Routing to fallback model", extra={"original": model, "fallback": fallback_model})
                return self.route(fallback_model)
            else:
                raise ProviderUnavailableError(f"Circuit breaker is open for {provider_name} and no fallback available", provider=provider_name)
                
        return self.providers[provider_name]

model_router = ModelRouter()
