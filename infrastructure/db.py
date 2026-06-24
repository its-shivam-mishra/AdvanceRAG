from typing import Optional, Type
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

from domain.user import User


class Database:
    def __init__(self, database_url: Optional[str]):
        self._database_url = database_url
        self._engine: Optional[AsyncEngine] = None
        self._sessionmaker = None

    async def connect(self):
        if not self._database_url:
            raise RuntimeError("No database URL provided")
        # normalize postgres sync URL to async driver if needed
        database_url = self._database_url
        if database_url.startswith("postgresql://"):
            database_url = database_url.replace("postgresql://", "postgresql+asyncpg://", 1)
        # create async engine
        self._engine = create_async_engine(database_url, future=True, echo=False)
        self._sessionmaker = sessionmaker(self._engine, class_=AsyncSession, expire_on_commit=False)
        # quick smoke-test query
        async with self._engine.connect() as conn:
            await conn.execute(text("SELECT 1"))

    async def disconnect(self):
        if self._engine:
            await self._engine.dispose()

    def get_session(self) -> AsyncSession:
        if not self._sessionmaker:
            raise RuntimeError("Database not connected")
        return self._sessionmaker()

    async def create_tables(self, base: Type):
        if not self._engine:
            raise RuntimeError("Database not connected")
        async with self._engine.begin() as conn:
            from domain.user import Base as UserBase
            from domain.document import Base as DocumentBase
            from domain.chunk import Base as ChunkBase
            from domain.chat import Base as ChatBase
            from domain.audit import Base as AuditBase
            await conn.run_sync(UserBase.metadata.create_all)
            await conn.run_sync(DocumentBase.metadata.create_all)
            await conn.run_sync(ChunkBase.metadata.create_all)
            await conn.run_sync(ChatBase.metadata.create_all)
            await conn.run_sync(AuditBase.metadata.create_all)

    async def seed_users(self, session: AsyncSession, users: list[dict]):
        for user_data in users:
            existing = await session.execute(select(User).filter_by(username=user_data["username"]))
            if existing.scalar_one_or_none() is None:
                session.add(User(**user_data))
        await session.commit()
