import requests
import json
from typing import List, Dict, Any, Generator
from .base_provider import BaseProvider
from ..config.settings import settings
from ..core.exception_handler import ProviderUnavailableError, RateLimitError, AuthenticationError

class GeminiProvider(BaseProvider):
    def _get_url(self, actual_model: str, stream: bool = False):
        if not settings.GEMINI_API_KEY:
            raise AuthenticationError("Gemini API key missing", provider="gemini")
        
        base_url = "https://generativelanguage.googleapis.com/v1beta/models"
        endpoint = "streamGenerateContent" if stream else "generateContent"
        return f"{base_url}/{actual_model}:{endpoint}?key={settings.GEMINI_API_KEY}"

    def _handle_errors(self, response):
        if response.status_code == 400:
            raise AuthenticationError("Invalid Gemini API request/key", provider="gemini")
        elif response.status_code == 429:
            raise RateLimitError("Gemini Rate limit exceeded", provider="gemini")
        elif response.status_code >= 500:
            raise ProviderUnavailableError(f"Gemini error {response.status_code}", provider="gemini")
        
        response.raise_for_status()

    def _format_messages(self, messages: List[Dict[str, str]]):
        contents = []
        for msg in messages:
            role = "user" if msg["role"] in ["user", "system"] else "model"
            contents.append({
                "role": role,
                "parts": [{"text": msg["content"]}]
            })
        return {"contents": contents}

    def chat(self, messages: List[Dict[str, str]], model: str) -> Dict[str, Any]:
        actual_model = model.split("/")[-1]
        url = self._get_url(actual_model)
        payload = self._format_messages(messages)
        
        response = requests.post(url, json=payload, headers={"Content-Type": "application/json"})
        self._handle_errors(response)
        
        data = response.json()
        
        # Extract usage
        usage_md = data.get("usageMetadata", {})
        prompt_tokens = usage_md.get("promptTokenCount", 0)
        completion_tokens = usage_md.get("candidatesTokenCount", 0)
        total_tokens = usage_md.get("totalTokenCount", 0)
        
        text = ""
        if data.get("candidates") and data["candidates"][0].get("content"):
            parts = data["candidates"][0]["content"].get("parts", [])
            if parts:
                text = parts[0].get("text", "")
                
        return {
            "content": text,
            "tokens": total_tokens,
            "model": model,
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens
            }
        }

    def stream(self, messages: List[Dict[str, str]], model: str) -> Generator[Dict[str, Any], None, None]:
        actual_model = model.split("/")[-1]
        url = self._get_url(actual_model, stream=True)
        # Using alt=sse for Server Sent Events
        url += "&alt=sse"
        
        payload = self._format_messages(messages)
        
        response = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, stream=True)
        self._handle_errors(response)
        
        for line in response.iter_lines():
            if line:
                line_text = line.decode('utf-8')
                if line_text.startswith("data: "):
                    data_str = line_text[6:].strip()
                    if not data_str:
                        continue
                        
                    data = json.loads(data_str)
                    
                    if "candidates" in data and data["candidates"]:
                        parts = data["candidates"][0].get("content", {}).get("parts", [])
                        if parts:
                            yield {
                                "token": parts[0].get("text", ""),
                                "finished": False,
                                "usage": None
                            }
                            
                    # If this is the final chunk with usageMetadata
                    if "usageMetadata" in data:
                        md = data["usageMetadata"]
                        yield {
                            "token": "",
                            "finished": True,
                            "usage": {
                                "prompt_tokens": md.get("promptTokenCount", 0),
                                "completion_tokens": md.get("candidatesTokenCount", 0),
                                "total_tokens": md.get("totalTokenCount", 0)
                            }
                        }
