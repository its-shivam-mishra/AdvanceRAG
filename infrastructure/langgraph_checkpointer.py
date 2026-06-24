import os
from contextlib import asynccontextmanager
import aiosqlite
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

class CheckpointerFactory:
    _pool: aiosqlite.Connection = None

    @classmethod
    async def get_saver(cls) -> AsyncSqliteSaver:
        """
        Returns a connected AsyncSqliteSaver.
        Maintains a global connection to the checkpoints DB.
        """
        if cls._pool is None:
            db_path = os.getenv("CHECKPOINT_DB_PATH", "checkpoints.sqlite")
            cls._pool = await aiosqlite.connect(db_path)
            saver = AsyncSqliteSaver(cls._pool)
            await saver.setup()
        
        return AsyncSqliteSaver(cls._pool)

    @classmethod
    async def close(cls):
        if cls._pool:
            await cls._pool.close()
            cls._pool = None
