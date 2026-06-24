import importlib
from datetime import timedelta
from httpx import AsyncClient, ASGITransport

from infrastructure.auth import create_access_token
from core.settings import Settings

settings = Settings()


async def test_valid_auth_reaches_protected_endpoint(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    token = create_access_token("shivam1", "Admin", expires_delta=timedelta(minutes=5))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        r = await ac.get("/protected", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200
        assert r.json()["role"] == "Admin"


async def test_missing_auth_returns_401(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        r = await ac.get("/protected")
        assert r.status_code == 401


async def test_expired_or_invalid_auth_returns_401(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    expired_token = create_access_token("shivam1", "Admin", expires_delta=timedelta(seconds=-10))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        r = await ac.get("/protected", headers={"Authorization": f"Bearer {expired_token}"})
        assert r.status_code == 401
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        r = await ac.get("/protected", headers={"Authorization": "Bearer malformed.token.here"})
        assert r.status_code == 401


async def test_rbac_enforcement_returns_403(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    token = create_access_token("shivam2", "Developer", expires_delta=timedelta(minutes=5))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        r = await ac.get("/protected", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 403
