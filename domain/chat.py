from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from datetime import datetime
from domain.user import Base

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True)
    username = Column(String(128), ForeignKey("users.username", ondelete="CASCADE"), nullable=False)
    title = Column(String(256), nullable=False, default="New Chat")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
