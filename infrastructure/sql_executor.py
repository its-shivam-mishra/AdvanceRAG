import re
import logging
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger("infrastructure.sql_executor")

# Keywords that indicate DML or DDL
UNSAFE_KEYWORDS = [
    r"\bDROP\b",
    r"\bUPDATE\b",
    r"\bDELETE\b",
    r"\bINSERT\b",
    r"\bALTER\b",
    r"\bGRANT\b",
    r"\bREVOKE\b",
    r"\bTRUNCATE\b"
]

class SqlExecutor:
    
    @classmethod
    def _is_safe(cls, query: str) -> bool:
        """Checks if the query contains any unsafe DDL/DML keywords."""
        upper_query = query.upper()
        for pattern in UNSAFE_KEYWORDS:
            if re.search(pattern, upper_query):
                return False
        return True

    @classmethod
    def _apply_limit(cls, query: str, limit: int = 100) -> str:
        """Appends a LIMIT clause to prevent returning excessive rows."""
        upper_query = query.upper()
        if "LIMIT " not in upper_query:
            query = query.strip()
            if query.endswith(";"):
                query = query[:-1]
            query = f"{query} LIMIT {limit};"
        return query

    @classmethod
    async def execute(cls, session: AsyncSession, query: str) -> list[dict]:
        """
        Executes a read-only SQL query against the session safely.
        """
        if not cls._is_safe(query):
            raise ValueError("Query blocked: execution of DML/DDL commands is strictly prohibited.")
            
        safe_query = cls._apply_limit(query, 100)
        
        try:
            result = await session.execute(text(safe_query))
            rows = result.mappings().fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"SQL execution error: {str(e)}")
            raise e
