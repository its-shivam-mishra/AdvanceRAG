from datetime import timedelta

from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from api.middleware import CorrelationIdMiddleware
from api.routes import documents, search, chat
from core.settings import Settings
from core import logging_config
from domain.user import Base as UserBase
from domain.document import Base as DocumentBase
from infrastructure.auth import authorize_request, create_access_token
from infrastructure.db import Database
from infrastructure.telemetry import setup_telemetry
import logging

logger = logging.getLogger("api.main")
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

# configure basic logging
logging_config.configure_logging()

settings = Settings()
app = FastAPI(title="Advanced RAG API")
setup_telemetry(app)

app.add_middleware(CorrelationIdMiddleware)

# database helper
db = Database(settings.database_url)

# Set database for routes
documents.set_db(db)
search.set_db(db)
chat.set_db(db)

# Include routers
app.include_router(documents.router)
app.include_router(search.router)
app.include_router(chat.router)

import os
os.makedirs("frontend", exist_ok=True)
app.mount("/static", StaticFiles(directory="frontend"), name="static")


@app.on_event("startup")
async def startup():
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is required for startup")
    await db.connect()
    await db.create_tables(UserBase)
    await db.create_tables(DocumentBase)
    async with db.get_session() as session:
        await db.seed_users(
            session,
            [
                {
                    "username": "shivam1",
                    "password_hash": "Abc@12345",
                    "role": "Admin",
                    "department": "IT",
                    "tenant": "TenantA"
                },
                {
                    "username": "shivam2",
                    "password_hash": "Abc@12345",
                    "role": "Developer",
                    "department": "Engineering",
                    "tenant": "TenantB"
                },
            ],
        )


@app.on_event("shutdown")
async def shutdown():
    await db.disconnect()


@app.get("/")
async def serve_index():
    return FileResponse(os.path.join("frontend", "index.html"))

@app.get("/ping")
async def ping():
    return {"status": "ok"}


@app.get("/protected")
async def protected(payload: dict = Depends(authorize_request("Admin"))):
    return {"status": "authorized", "user": payload.get("sub"), "role": payload.get("role")}


@app.get("/token/admin")
async def generate_admin_token():
    token = create_access_token("shivam1", "Admin", expires_delta=timedelta(minutes=5))
    return {"access_token": token}

@app.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    async with db.get_session() as session:
        from domain.user import User
        result = await session.execute(select(User).filter_by(username=form_data.username))
        user = result.scalar_one_or_none()
        
        if not user or user.password_hash != form_data.password:
            raise HTTPException(status_code=401, detail="Invalid username or password")
            
        token = create_access_token(user.username, user.role, department=user.department, tenant=user.tenant, expires_delta=timedelta(hours=24))
        return {"access_token": token, "token_type": "bearer"}
