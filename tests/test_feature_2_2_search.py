import importlib
import json
import pytest
from httpx import AsyncClient, ASGITransport

from infrastructure.auth import create_access_token
from domain.chunk import DocumentChunk
from domain.user import User

class MockEmbeddings:
    def __init__(self, api_key, endpoint):
        pass
    async def embed_chunks(self, chunks):
        results = []
        for c in chunks:
            if "policy" in c.lower():
                results.append([1.0, 0.0, 0.0])
            elif "user b" in c.lower():
                results.append([0.0, 1.0, 0.0])
            else:
                results.append([0.0, 0.0, 1.0])
        return results

@pytest.mark.asyncio
async def test_search_accurate_retrieval(monkeypatch):
    """Test 2.2.A: A query for a specific policy returns the correct chunk."""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///file:mem_search_1?mode=memory&cache=shared&uri=true")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "fake")
    monkeypatch.setattr("api.routes.search.AzureOpenAIEmbeddings", MockEmbeddings)
    monkeypatch.setattr("api.routes.documents.AzureOpenAIEmbeddings", MockEmbeddings)

    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    await main_mod.startup()
    
    # Manually insert some chunks
    from api.routes.search import get_db
    db = await get_db()
    async with db.get_session() as session:
        chunk1 = DocumentChunk(document_id=1, text="This is the corporate policy.", embedding=json.dumps([1.0, 0.0, 0.0]), tenant="TenantA")
        chunk2 = DocumentChunk(document_id=1, text="Random text here.", embedding=json.dumps([0.0, 0.0, 1.0]), tenant="TenantA")
        session.add_all([chunk1, chunk2])
        await session.commit()

    token = create_access_token("shivam1", "Admin", tenant="TenantA")
    headers = {"Authorization": f"Bearer {token}"}
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/search/?q=corporate policy", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        assert len(data["results"]) == 2
        # The first result should be the policy because its embedding matches perfectly
        assert data["results"][0]["text"] == "This is the corporate policy."
        assert data["results"][0]["score"] > 0.9

@pytest.mark.asyncio
async def test_search_tenant_isolation(monkeypatch):
    """Test 2.2.B: Verify underlying query strictly filters out other tenants."""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///file:mem_search_2?mode=memory&cache=shared&uri=true")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "fake")
    monkeypatch.setattr("api.routes.search.AzureOpenAIEmbeddings", MockEmbeddings)
    
    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    await main_mod.startup()
    
    from api.routes.search import get_db
    db = await get_db()
    async with db.get_session() as session:
        chunk_a = DocumentChunk(document_id=1, text="Tenant A data", embedding=json.dumps([0.0, 0.0, 1.0]), tenant="TenantA")
        chunk_b = DocumentChunk(document_id=2, text="Tenant B data", embedding=json.dumps([0.0, 0.0, 1.0]), tenant="TenantB")
        session.add_all([chunk_a, chunk_b])
        await session.commit()

    # User in TenantA
    token_a = create_access_token("user_a", "Developer", tenant="TenantA")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/search/?q=data", headers=headers_a)
        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) == 1
        assert data["results"][0]["text"] == "Tenant A data"

@pytest.mark.asyncio
async def test_search_empty_results(monkeypatch):
    """Test 2.2.C: Query unrelated to any indexed documents returns empty array."""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///file:mem_search_3?mode=memory&cache=shared&uri=true")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "fake")
    monkeypatch.setattr("api.routes.search.AzureOpenAIEmbeddings", MockEmbeddings)
    
    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    await main_mod.startup()
    
    token = create_access_token("shivam1", "Admin", tenant="TenantA")
    headers = {"Authorization": f"Bearer {token}"}
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # The database has no chunks, so it should return []
        response = await ac.get("/api/v1/search/?q=hello", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["results"] == []
