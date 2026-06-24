import importlib
import io
import pytest
from httpx import AsyncClient, ASGITransport


@pytest.mark.asyncio
async def test_valid_upload_202_accepted(monkeypatch):
    """Test 2.1.A: Valid upload returns 202/200 Accepted."""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///test_1.db")
    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    await main_mod.startup()
    
    txt_content = b"This is a test document for ingestion. " * 100
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post(
            "/api/v1/documents/upload",
            files={"file": ("test.txt", io.BytesIO(txt_content), "text/plain")}
        )
        assert response.status_code in [200, 202]
        data = response.json()
        assert "document_id" in data
        assert data.get("status") == "Accepted"


@pytest.mark.asyncio
async def test_invalid_file_type_400(monkeypatch):
    """Test 2.1.B: Unsupported file type returns 400 Bad Request."""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///test_2.db")
    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    await main_mod.startup()
    
    exe_content = b"MZ\x90\x00\x03"  # EXE file header
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post(
            "/api/v1/documents/upload",
            files={"file": ("malware.exe", io.BytesIO(exe_content), "application/octet-stream")}
        )
        assert response.status_code == 400


def test_chunking_logic_overlapping():
    """Test 2.1.C: Verify overlapping chunk logic."""
    from infrastructure.chunking_service import ChunkingService
    
    service = ChunkingService(chunk_size=10, overlap=3)
    text = "word1 word2 word3 word4 word5 word6 word7 word8 word9 word10 word11 word12"
    chunks = service.chunk(text)
    
    assert len(chunks) > 1
    assert "word1" in chunks[0]
    assert "word10" in chunks[-1]


@pytest.mark.asyncio
async def test_status_tracking_pending_to_indexed(monkeypatch):
    """Test 2.1.D: Document status transitions correctly."""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///test_4.db")
    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    await main_mod.startup()
    
    txt_content = b"This is test document content for ingestion testing. " * 50
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post(
            "/api/v1/documents/upload",
            files={"file": ("test.txt", io.BytesIO(txt_content), "text/plain")}
        )
        assert response.status_code in [200, 202]
        doc_id = response.json()["document_id"]

    import asyncio
    from domain.document import Document
    from sqlalchemy import select
    from api.routes.documents import get_db
    
    db = await get_db()

    # Check status right after upload
    async with db.get_session() as session:
        result = await session.execute(select(Document).where(Document.id == doc_id))
        doc = result.scalar_one()
        assert doc.status in ["Pending", "Processing", "Indexed"], f"Status is {doc.status}"
        
    # Wait and poll for the document status to become Indexed
    final_status = None
    for _ in range(20):
        async with db.get_session() as session:
            result = await session.execute(select(Document).where(Document.id == doc_id))
            doc = result.scalar_one()
            final_status = doc.status
            if final_status in ["Indexed", "Failed"]:
                break
        await asyncio.sleep(0.1)
        
    assert final_status == "Indexed", f"Expected Indexed but got {final_status}"
