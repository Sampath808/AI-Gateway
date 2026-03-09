from abc import ABC, abstractmethod
from typing import List, Dict, Any, Generator

class BaseProvider(ABC):
    
    @abstractmethod
    def chat(self, messages: List[Dict[str, str]], model: str) -> Dict[str, Any]:
        """
        Synchronous chat completion.
        
        Must return format:
        {
            "content": "...",
            "tokens": int,
            "model": "...",
            "usage": {
                "prompt_tokens": int,
                "completion_tokens": int,
                "total_tokens": int
            }
        }
        """
        pass

    @abstractmethod
    def stream(self, messages: List[Dict[str, str]], model: str) -> Generator[Dict[str, Any], None, None]:
        """
        Streaming chat completion.
        Yields chunk format:
        {
            "token": "...",
            "finished": bool,
            "usage": None or {...} (only in final chunk if available)
        }
        """
        pass
