import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from core.settings import Settings

logger = logging.getLogger("infrastructure.auth")
security = HTTPBearer(auto_error=False)

settings = Settings()


def create_access_token(subject: str, role: str, department: Optional[str] = None, tenant: Optional[str] = None, expires_delta: Optional[timedelta] = None) -> str:
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(seconds=settings.jwt_expiration_seconds))
    payload = {
        "sub": subject,
        "role": role,
        "department": department,
        "tenant": tenant,
        "exp": expire,
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token


def validate_jwt(credentials: HTTPAuthorizationCredentials = Security(security)) -> dict:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")

    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Expired token")
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.PyJWTError:
        logger.warning("Invalid token")
        raise HTTPException(status_code=401, detail="Invalid token")


def authorize_request(required_role: str):
    def dependency(payload: dict = Security(validate_jwt)) -> dict:
        user_role = payload.get("role")
        if not user_role:
            raise HTTPException(status_code=401, detail="Invalid token payload")
        if user_role != required_role:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return payload

    return dependency
