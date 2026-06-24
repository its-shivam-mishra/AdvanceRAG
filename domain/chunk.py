from sqlalchemy import Column, Integer, String, Text, ForeignKey
from domain.document import Base

class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    text = Column(Text, nullable=False)
    embedding = Column(Text, nullable=False)  # JSON string of floats
    role = Column(String(64), nullable=True)
    department = Column(String(128), nullable=True)
    tenant = Column(String(128), nullable=True)
