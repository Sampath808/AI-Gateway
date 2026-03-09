import sqlite3
import time
import os
os.environ["DATABASE_PATH"] = "gochannel_ai_gateway/gochannel_gateway.db"

from fastapi.testclient import TestClient

from gochannel_ai_gateway.main import app
from gochannel_ai_gateway.config.settings import settings

client = TestClient(app)

def setup_test_db():
    # Make sure we point to the DB inside the gateway folder
    conn = sqlite3.connect("gochannel_ai_gateway/gochannel_gateway.db")
    cur = conn.cursor()
    
    # 1. Create a tenant
    cur.execute("INSERT OR REPLACE INTO tenants (id, name, created_at) VALUES ('tenant-test-1', 'Test Tenant', ?)", (int(time.time()),))
    
    # 2. Create an API key with channel_chatbot_id
    cur.execute("INSERT OR REPLACE INTO api_keys (id, tenant_id, channel_chatbot_id, api_key, created_at) VALUES ('key-test-1', 'tenant-test-1', 'chatbot-test-1', 'test_api_key_123', ?)", (int(time.time()),))
    
    # 3. Mute budget limits temporarily or set high
    cur.execute("INSERT OR REPLACE INTO budgets (tenant_id, channel_chatbot_id, monthly_limit, current_usage, updated_at) VALUES ('tenant-test-1', 'chatbot-test-1', 1000.0, 0.0, ?)", (int(time.time()),))
    
    # 4. Insert dummy provider models
    cur.execute("INSERT OR REPLACE INTO models (id, provider, model_name, created_at) VALUES ('openai/test-model', 'openai', 'test-model', ?)", (int(time.time()),))

    conn.commit()
    conn.close()

def test_missing_api_key():
    response = client.post("/ai/chat", json={
        "tenant_id": "tenant-test-1",
        "channel_chatbot_id": "chatbot-test-1",
        "model": "openai/test-model",
        "messages": [{"role": "user", "content": "hello"}]
    })
    assert response.status_code == 401

def test_management_api():
    # 1. Create a Tenant
    resp = client.post("/management/v1/tenants", json={"name": "New Test Tenant"})
    print("Tenant Create:", resp.json())
    assert resp.status_code == 200
    tenant_id = resp.json()["id"]
    
    # 2. Create API Key
    resp = client.post("/management/v1/api_keys", json={"tenant_id": tenant_id, "channel_chatbot_id": "chatbot-99"})
    print("API Key Create:", resp.json())
    assert resp.status_code == 200
    api_key = resp.json()
    assert api_key["tenant_id"] == tenant_id
    assert api_key["channel_chatbot_id"] == "chatbot-99"
    assert "api_key" in api_key
    
    # 3. Update Budget
    resp = client.post("/management/v1/budgets", json={"tenant_id": tenant_id, "channel_chatbot_id": "chatbot-99", "monthly_limit": 500.0})
    assert resp.status_code == 200
    
    # 4. Get Usage
    resp = client.get(f"/management/v1/usage?tenant_id={tenant_id}&channel_chatbot_id=chatbot-99")
    assert resp.status_code == 200
    usage = resp.json()
    assert usage["monthly_limit"] == 500.0
    assert usage["current_usage"] == 0.0
    
    # 5. Get Models
    resp = client.get("/management/v1/models")
    assert resp.status_code == 200
    models = resp.json()["models"]
    assert len(models) >= 1
    
    print("Management API tests: PASSED")

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

if __name__ == "__main__":
    setup_test_db()
    
    try:
        test_missing_api_key()
        print("Missing API key test: PASSED")
        
        test_management_api()
        
        test_health()
        print("Health test: PASSED")
        
        print("Basic tests passed. End-to-End LLM tests would require actual API keys.")
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Test FAILED: {e}")
