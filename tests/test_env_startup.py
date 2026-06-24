import importlib
import pytest
from httpx import AsyncClient, ASGITransport


async def test_missing_database_url(monkeypatch):
    # ensure DATABASE_URL is empty so startup validation fails
    monkeypatch.setenv("DATABASE_URL", "")
    # reload app module so settings pick up env change
    import api.main as main_mod
    importlib.reload(main_mod)
    with pytest.raises(RuntimeError, match="DATABASE_URL is required"):
        await main_mod.startup()
