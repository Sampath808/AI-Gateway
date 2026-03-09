import requests
import json
from typing import List, Dict, Any, Generator
from .base_provider import BaseProvider
from ..config.settings import settings
from ..core.exception_handler import ProviderUnavailableError, RateLimitError, AuthenticationError

class OpenAIProvider(BaseProvider):
    def _get_headers(self):
        if not settings.OPENAI_API_KEY:
            raise AuthenticationError("OpenAI API key missing", provider="openai")
        return {
            "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
            "Content-Type": "application/json"
        }

    def _handle_errors(self, response):
        if response.status_code == 401:
            raise AuthenticationError("Invalid OpenAI API key", provider="openai")
        elif response.status_code == 429:
            raise RateLimitError("OpenAI Rate limit exceeded", provider="openai")
        elif response.status_code >= 500:
            raise ProviderUnavailableError(f"OpenAI error {response.status_code}", provider="openai")
        
        response.raise_for_status()

    def chat(self, messages: List[Dict[str, str]], model: str) -> Dict[str, Any]:
        actual_model = model.split("/")[-1]
        url = "https://api.openai.com/v1/chat/completions"
        payload = {
            "model": actual_model,
            "messages": messages
        }
        
        response = requests.post(url, json=payload, headers=self._get_headers())
        self._handle_errors(response)
        
        data = response.json()
        return {
            "content": data["choices"][0]["message"]["content"],
            "tokens": data["usage"]["total_tokens"],
            "model": model,
            "usage": data["usage"]
        }

    def stream(self, messages: List[Dict[str, str]], model: str) -> Generator[Dict[str, Any], None, None]:
        actual_model = model.split("/")[-1]
        url = "https://api.openai.com/v1/chat/completions"
        payload = {
            "model": actual_model,
            "messages": messages,
            "stream": True,
            "stream_options": {"include_usage": True}
        }
        
        response = requests.post(url, json=payload, headers=self._get_headers(), stream=True)
        self._handle_errors(response)
        
        for line in response.iter_lines():
            if line:
                line_text = line.decode('utf-8')
                if line_text.startswith("data: ") and line_text != "data: [DONE]":
                    data = json.loads(line_text[6:])
                    
                    if not data["choices"]:
                        # Usage chunk
                        if "usage" in data and data["usage"]:
                            yield {
                                "token": "",
                                "finished": True,
                                "usage": data["usage"]
                            }
                        continue
                        
                    delta = data["choices"][0]["delta"]
                    content = delta.get("content", "")
                    
                    yield {
                        "token": content,
                        "finished": False,
                        "usage": None
                    }
