from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
import uuid
import logging

logger = logging.getLogger("api.middleware")


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
        request.state.correlation_id = correlation_id
        logger.info(f"correlation_id={correlation_id} path={request.url.path}")
        response: Response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        logger.info(f"correlation_id={correlation_id} status={response.status_code}")
        return response
