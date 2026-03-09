"""
LLM Adapter Classes for Multi-Provider Support
Provides a unified interface for different LLM providers with tool/function calling support.
"""

import logging
from typing import Dict, List, Any, Optional
from abc import ABC, abstractmethod
import openai
import anthropic
from google import genai
import httpx

logger = logging.getLogger(__name__)


class LLMAdapter(ABC):
    """Base adapter class for LLM providers."""
    
    def __init__(self, api_key: str, model: str, temperature: float = 0.7, max_tokens: int = 256, top_p: float = 0.9):
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.top_p = top_p
    
    @abstractmethod
    def supports_tools(self) -> bool:
        """Check if this provider/model supports function calling."""
        pass
    
    @abstractmethod
    def generate_with_tools(
        self, 
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate response with optional tool/function calling support.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            tools: Optional list of tool definitions in OpenAI format
            system_prompt: Optional system prompt
            
        Returns:
            Dict with keys:
                - content: str (the response text)
                - tool_calls: list (if tools were called)
                - usage: dict (token usage info)
        """
        pass
    
    @abstractmethod
    def generate_simple(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Generate simple text response without tools."""
        pass


class OpenAIAdapter(LLMAdapter):
    """Adapter for OpenAI models (GPT-5, GPT-4, o1, etc.)"""
    
    def supports_tools(self) -> bool:
        # All modern OpenAI models support function calling
        return True
    
    def generate_with_tools(
        self, 
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """Use OpenAI API with optional tool calling."""
        try:
            client = openai.OpenAI(api_key=self.api_key)
            
            # Prepare messages
            api_messages = []
            if system_prompt:
                api_messages.append({"role": "system", "content": system_prompt})
            api_messages.extend(messages)
            
            # Build request params
            params = {
                "model": self.model,
                "messages": api_messages,
                "temperature": self.temperature,
                "max_tokens": self.max_tokens,
                "top_p": self.top_p
            }
            
            # Add tools if provided
            if tools:
                params["tools"] = tools
                params["tool_choice"] = "auto"
            
            response = client.chat.completions.create(**params)
            
            # Extract response
            message = response.choices[0].message
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
            
            result = {
                "content": message.content or "",
                "usage": usage,
                "model": response.model
            }
            
            # Add tool calls if present
            if hasattr(message, 'tool_calls') and message.tool_calls:
                result["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": tc.type,
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    }
                    for tc in message.tool_calls
                ]
            
            return result
            
        except Exception as e:
            logger.error(f"OpenAI adapter error: {e}", exc_info=True)
            raise
    
    def generate_simple(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Simple completion without tools."""
        return self.generate_with_tools(messages, tools=None, system_prompt=system_prompt)


class AnthropicAdapter(LLMAdapter):
    """Adapter for Anthropic Claude models."""
    
    def supports_tools(self) -> bool:
        # Claude 3+ models support function calling
        return "claude-3" in self.model.lower() or "claude-4" in self.model.lower()
    
    def generate_with_tools(
        self, 
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """Use Anthropic SDK with optional tool calling."""
        try:
            client = anthropic.Anthropic(api_key=self.api_key)
            
            # Build request params
            params = {
                "model": self.model,
                "max_tokens": self.max_tokens,
                "temperature": self.temperature,
                "top_p": self.top_p,
                "messages": messages
            }
            
            if system_prompt:
                params["system"] = system_prompt
            
            # Add tools if provided (convert from OpenAI format to Anthropic format)
            if tools:
                params["tools"] = [
                    {
                        "name": tool["function"]["name"],
                        "description": tool["function"].get("description", ""),
                        "input_schema": tool["function"].get("parameters", {})
                    }
                    for tool in tools
                ]
            
            response = client.messages.create(**params)
            
            # Extract usage
            usage = {
                "prompt_tokens": response.usage.input_tokens,
                "completion_tokens": response.usage.output_tokens,
                "total_tokens": response.usage.input_tokens + response.usage.output_tokens
            }
            
            result = {
                "content": "",
                "usage": usage,
                "model": response.model
            }
            
            # Process content blocks
            for block in response.content:
                if block.type == "text":
                    result["content"] += block.text
                elif block.type == "tool_use":
                    if "tool_calls" not in result:
                        result["tool_calls"] = []
                    result["tool_calls"].append({
                        "id": block.id,
                        "type": "function",
                        "function": {
                            "name": block.name,
                            "arguments": str(block.input)
                        }
                    })
            
            return result
            
        except Exception as e:
            logger.error(f"Anthropic adapter error: {e}", exc_info=True)
            raise
    
    def generate_simple(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Simple completion without tools."""
        return self.generate_with_tools(messages, tools=None, system_prompt=system_prompt)


class GoogleAdapter(LLMAdapter):
    """Adapter for Google Gemini models."""
    
    def supports_tools(self) -> bool:
        # Gemini models support function calling
        return True
    
    def generate_with_tools(
        self, 
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """Use Google GenAI SDK with optional tool calling."""
        try:
            client = genai.Client(api_key=self.api_key)
            
            # Build prompt from messages
            full_prompt = ""
            if system_prompt:
                full_prompt += f"{system_prompt}\n\n"
            
            for msg in messages:
                role = "User" if msg["role"] == "user" else "Assistant"
                full_prompt += f"{role}: {msg['content']}\n"
            
            # Build config
            config = {
                "temperature": self.temperature,
                "max_output_tokens": self.max_tokens,
                "top_p": self.top_p
            }
            
            # Note: Gemini tool calling requires different API structure
            # For now, we'll do simple generation
            response = client.models.generate_content(
                model=self.model,
                contents=full_prompt,
                config=config
            )
            
            # Extract usage
            usage = None
            if hasattr(response, 'usage_metadata'):
                usage = {
                    "prompt_tokens": response.usage_metadata.prompt_token_count,
                    "completion_tokens": response.usage_metadata.candidates_token_count,
                    "total_tokens": response.usage_metadata.total_token_count
                }
            
            return {
                "content": response.text,
                "usage": usage,
                "model": self.model
            }
            
        except Exception as e:
            logger.error(f"Google adapter error: {e}", exc_info=True)
            raise
    
    def generate_simple(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Simple completion without tools."""
        return self.generate_with_tools(messages, tools=None, system_prompt=system_prompt)


class OpenRouterAdapter(LLMAdapter):
    """Adapter for OpenRouter (unified gateway to 400+ models)."""
    
    def supports_tools(self) -> bool:
        # OpenRouter supports tools for compatible models
        model_lower = self.model.lower()
        return any(provider in model_lower for provider in ['gpt', 'claude', 'gemini'])
    
    def generate_with_tools(
        self, 
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """Use OpenRouter API with optional tool calling."""
        try:
            api_messages = []
            if system_prompt:
                api_messages.append({"role": "system", "content": system_prompt})
            api_messages.extend(messages)
            
            payload = {
                "model": self.model,
                "messages": api_messages,
                "temperature": self.temperature,
                "max_tokens": self.max_tokens,
                "top_p": self.top_p
            }
            
            # Add tools if provided
            if tools:
                payload["tools"] = tools
                payload["tool_choice"] = "auto"
            
            with httpx.Client() as client:
                response = client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json=payload,
                    timeout=60.0
                )
                response.raise_for_status()
                data = response.json()
            
            # Extract usage
            usage = None
            if "usage" in data:
                usage = {
                    "prompt_tokens": data["usage"].get("prompt_tokens", 0),
                    "completion_tokens": data["usage"].get("completion_tokens", 0),
                    "total_tokens": data["usage"].get("total_tokens", 0)
                }
            
            message = data["choices"][0]["message"]
            result = {
                "content": message.get("content", ""),
                "usage": usage,
                "model": data.get("model", self.model)
            }
            
            # Add tool calls if present
            if "tool_calls" in message and message["tool_calls"]:
                result["tool_calls"] = message["tool_calls"]
            
            return result
            
        except Exception as e:
            logger.error(f"OpenRouter adapter error: {e}", exc_info=True)
            raise
    
    def generate_simple(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Simple completion without tools."""
        return self.generate_with_tools(messages, tools=None, system_prompt=system_prompt)


def get_adapter(provider: str, api_key: str, model: str, **kwargs) -> LLMAdapter:
    """Factory function to get the appropriate adapter for a provider."""
    adapters = {
        "openai": OpenAIAdapter,
        "anthropic": AnthropicAdapter,
        "google": GoogleAdapter,
        "openrouter": OpenRouterAdapter
    }
    
    adapter_class = adapters.get(provider.lower())
    if not adapter_class:
        raise ValueError(f"Unsupported provider: {provider}. Supported: {list(adapters.keys())}")
    
    return adapter_class(api_key=api_key, model=model, **kwargs)
