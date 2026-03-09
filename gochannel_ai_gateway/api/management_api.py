import sqlite3
import time
import uuid
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..config.settings import settings

router = APIRouter()

def _get_connection():
    return sqlite3.connect(settings.DATABASE_PATH)

class TenantCreate(BaseModel):
    name: str

class ApiKeyCreate(BaseModel):
    tenant_id: str
    channel_chatbot_id: str

class BudgetUpdate(BaseModel):
    tenant_id: str
    channel_chatbot_id: str
    monthly_limit: float

@router.post("/v1/tenants")
async def create_tenant(request: TenantCreate):
    conn = _get_connection()
    cur = conn.cursor()
    tenant_id = f"tenant-{uuid.uuid4().hex[:8]}"
    
    try:
        cur.execute(
            "INSERT INTO tenants (id, name, created_at) VALUES (?, ?, ?)",
            (tenant_id, request.name, int(time.time()))
        )
        conn.commit()
        return {"id": tenant_id, "name": request.name}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@router.post("/v1/api_keys")
async def create_api_key(request: ApiKeyCreate):
    conn = _get_connection()
    cur = conn.cursor()
    key_id = f"key-{uuid.uuid4().hex[:8]}"
    api_key = f"gck-{uuid.uuid4().hex}"
    
    try:
        # Verify tenant exists
        cur.execute("SELECT id FROM tenants WHERE id = ?", (request.tenant_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Tenant not found")
            
        cur.execute(
            "INSERT INTO api_keys (id, tenant_id, channel_chatbot_id, api_key, created_at) VALUES (?, ?, ?, ?, ?)",
            (key_id, request.tenant_id, request.channel_chatbot_id, api_key, int(time.time()))
        )
        conn.commit()
        return {"id": key_id, "tenant_id": request.tenant_id, "channel_chatbot_id": request.channel_chatbot_id, "api_key": api_key}
    except HTTPException:
        raise
    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Database integrity error. Check references.")
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@router.post("/v1/budgets")
async def update_budget(request: BudgetUpdate):
    conn = _get_connection()
    cur = conn.cursor()
    
    try:
        cur.execute(
            """
            INSERT INTO budgets (tenant_id, channel_chatbot_id, monthly_limit, updated_at) 
            VALUES (?, ?, ?, ?)
            ON CONFLICT(tenant_id, channel_chatbot_id) DO UPDATE SET 
                monthly_limit = excluded.monthly_limit,
                updated_at = excluded.updated_at
            """,
            (request.tenant_id, request.channel_chatbot_id, request.monthly_limit, int(time.time()))
        )
        conn.commit()
        return {"status": "success", "tenant_id": request.tenant_id, "channel_chatbot_id": request.channel_chatbot_id, "monthly_limit": request.monthly_limit}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@router.get("/v1/usage")
async def get_usage(tenant_id: str, channel_chatbot_id: str):
    conn = _get_connection()
    cur = conn.cursor()
    
    try:
        cur.execute(
            "SELECT monthly_limit, current_usage FROM budgets WHERE tenant_id = ? AND channel_chatbot_id = ?",
            (tenant_id, channel_chatbot_id)
        )
        row = cur.fetchone()
        
        if not row:
            return {"tenant_id": tenant_id, "channel_chatbot_id": channel_chatbot_id, "monthly_limit": 0.0, "current_usage": 0.0}
            
        return {
            "tenant_id": tenant_id, 
            "channel_chatbot_id": channel_chatbot_id,
            "monthly_limit": row[0], 
            "current_usage": row[1]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@router.get("/v1/models")
async def get_models():
    conn = _get_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("SELECT id, provider, model_name FROM models")
        rows = cur.fetchall()
        
        models = [
            {"id": row[0], "provider": row[1], "model_name": row[2]}
            for row in rows
        ]
        return {"models": models}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()
