import importlib
from httpx import AsyncClient, ASGITransport


async def test_db_connect_sqlite(monkeypatch):
    # use in-memory sqlite async driver for test
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        r = await ac.get("/")
        assert r.status_code == 200
        assert r.json().get("status") == "ok"
