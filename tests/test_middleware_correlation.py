import importlib
import logging
from httpx import AsyncClient, ASGITransport


async def test_correlation_header_and_log(monkeypatch, caplog):
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    # configure logging to capture messages
    import core.logging_config
    core.logging_config.configure_logging()
    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    caplog.set_level(logging.INFO)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        r = await ac.get("/")
        assert "X-Correlation-ID" in r.headers
        corr = r.headers["X-Correlation-ID"]
        # check logs contain correlation id
        found = any(corr in rec.getMessage() for rec in caplog.records)
        assert found, "Correlation ID not found in logs"
