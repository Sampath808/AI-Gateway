import requests
import json
from typing import List, Dict, Any, Generator
from .base_provider import BaseProvider
from ..config.settings import settings
from ..core.exception_handler import ProviderUnavailableError, RateLimitError, AuthenticationError

class AnthropicProvider(BaseProvider):
    def _get_headers(self):
        if not settings.ANTHROPIC_API_KEY:
            raise AuthenticationError("Anthropic API key missing", provider="anthropic")
        return {
            "x-api-key": settings.ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }

    def _handle_errors(self, response):
        if response.status_code == 401:
            raise AuthenticationError("Invalid Anthropic API key", provider="anthropic")
        elif response.status_code == 429:
            raise RateLimitError("Anthropic Rate limit exceeded", provider="anthropic")
        elif response.status_code >= 500:
            raise ProviderUnavailableError(f"Anthropic error {response.status_code}", provider="anthropic")
        
        response.raise_for_status()
        
    def _format_messages(self, messages: List[Dict[str, str]]):
        # Extract system prompt if present, as Anthropic takes it separately
        system_prompt = ""
        anthropic_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_prompt += msg["content"] + "\n"
            else:
                anthropic_messages.append(msg)
        return system_prompt.strip(), anthropic_messages

    def chat(self, messages: List[Dict[str, str]], model: str) -> Dict[str, Any]:
        actual_model = model.split("/")[-1]
        url = "https://api.anthropic.com/v1/messages"
        
        system_prompt, formatted_messages = self._format_messages(messages)
        
        payload = {
            "model": actual_model,
            "max_tokens": 4096,
            "messages": formatted_messages
        }
        if system_prompt:
            payload["system"] = system_prompt
            
        response = requests.post(url, json=payload, headers=self._get_headers())
        self._handle_errors(response)
        
        data = response.json()
        
        return {
            "content": data["content"][0]["text"],
            "tokens": data["usage"]["input_tokens"] + data["usage"]["output_tokens"],
            "model": model,
            "usage": {
                "prompt_tokens": data["usage"]["input_tokens"],
                "completion_tokens": data["usage"]["output_tokens"],
                "total_tokens": data["usage"]["input_tokens"] + data["usage"]["output_tokens"]
            }
        }

    def stream(self, messages: List[Dict[str, str]], model: str) -> Generator[Dict[str, Any], None, None]:
        actual_model = model.split("/")[-1]
        url = "https://api.anthropic.com/v1/messages"
        
        system_prompt, formatted_messages = self._format_messages(messages)
        
        payload = {
            "model": actual_model,
            "max_tokens": 4096,
            "messages": formatted_messages,
            "stream": True
        }
        if system_prompt:
            payload["system"] = system_prompt
            
        response = requests.post(url, json=payload, headers=self._get_headers(), stream=True)
        self._handle_errors(response)
        
        input_tokens = 0
        output_tokens = 0
        
        for line in response.iter_lines():
            if line:
                line_text = line.decode('utf-8')
                if line_text.startswith("data: "):
                    data_str = line_text[6:].strip()
                    if not data_str:
                        continue
                        
                    data = json.loads(data_str)
                    event_type = data.get("type")
                    
                    if event_type == "message_start":
                        input_tokens = data["message"]["usage"]["input_tokens"]
                    elif event_type == "content_block_delta":
                        yield {
                            "token": data["delta"]["text"],
                            "finished": False,
                            "usage": None
                        }
                    elif event_type == "message_delta":
                        output_tokens = data["usage"]["output_tokens"]
                    elif event_type == "message_stop":
                        yield {
                            "token": "",
                            "finished": True,
                            "usage": {
                                "prompt_tokens": input_tokens,
                                "completion_tokens": output_tokens,
                                "total_tokens": input_tokens + output_tokens
                            }
                        }
