from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(256), nullable=False)
    file_type = Column(String(64), nullable=False)
    status = Column(String(64), nullable=False, default="Pending")
    content = Column(Text, nullable=True)
    chunks_count = Column(Integer, nullable=True)
    role = Column(String(64), nullable=True)
    department = Column(String(128), nullable=True)
    tenant = Column(String(128), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
