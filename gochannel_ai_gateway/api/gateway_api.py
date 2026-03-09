from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

from ..core.gateway_engine import execute
from ..core.streaming_engine import stream_execute
from ..core.exception_handler import GatewayException

router = APIRouter()

class Message(BaseModel):
    role: str
    content: str
    
class ChatRequest(BaseModel):
    tenant_id: str
    channel_chatbot_id: str
    model: str
    messages: List[Message]

@router.post("/ai/chat")
async def chat_endpoint(request: ChatRequest, x_api_key: Optional[str] = Header(None)):
    if not x_api_key:
        raise HTTPException(status_code=401, detail="X-API-KEY header missing")
        
    try:
        messages_dict = [{"role": msg.role, "content": msg.content} for msg in request.messages]
        result = execute(
            api_key=x_api_key,
            tenant_id=request.tenant_id,
            channel_chatbot_id=request.channel_chatbot_id,
            model=request.model,
            messages=messages_dict
        )
        return result
    except GatewayException as e:
        raise HTTPException(status_code=400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/ai/stream")
async def stream_endpoint(request: ChatRequest, x_api_key: Optional[str] = Header(None)):
    if not x_api_key:
        raise HTTPException(status_code=401, detail="X-API-KEY header missing")
        
    try:
        messages_dict = [{"role": msg.role, "content": msg.content} for msg in request.messages]
        generator = stream_execute(
            api_key=x_api_key,
            tenant_id=request.tenant_id,
            channel_chatbot_id=request.channel_chatbot_id,
            model=request.model,
            messages=messages_dict
        )
        return StreamingResponse(generator, media_type="text/event-stream")
    except GatewayException as e:
        raise HTTPException(status_code=400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
