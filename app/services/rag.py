"""
RAG 服务（向后兼容）

实际实现已迁移到 app/rag/
"""
from app.rag import RAGService, DocumentParser

__all__ = ["RAGService", "DocumentParser"]
