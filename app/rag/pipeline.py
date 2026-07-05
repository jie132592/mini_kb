"""
RAG Pipeline

检索 -> 生成 完整流程
"""
from typing import List, Tuple
from sqlalchemy.orm import Session

from app.models import Document, KnowledgeBase
from app.rag.vectorizer import EmbeddingModel
from app.rag.store import VectorStore
from app.rag.llm import LLMModel


class RAGService:
    """RAG 服务"""

    def __init__(self, db: Session):
        self.db = db

    def retrieve(
        self,
        tenant_id: int,
        kb_id: int,
        query: str,
        top_k: int = 5,
        min_score: float = 0.2,
        user_department_id: int = None
    ) -> List[dict]:
        """
        检索相关段落

        Args:
            tenant_id: 租户 ID
            kb_id: 知识库 ID
            query: 查询文本
            top_k: 返回数量
            min_score: 最低相似度分数
            user_department_id: 用户所属部门 ID（用于部门可见性过滤）

        Returns:
            检索结果列表
        """
        query_vector = EmbeddingModel.embed_query(query)
        if query_vector is None:
            return []

        results = VectorStore.search(
            query_vector=query_vector,
            top_k=top_k * 3 if user_department_id else top_k,
            filter_conditions={"tenant_id": tenant_id, "kb_id": kb_id}
        )

        results = [r for r in results if r["score"] >= min_score]

        if user_department_id:
            accessible_kb_ids = set()
            all_kbs = self.db.query(KnowledgeBase).filter(
                KnowledgeBase.id.in_([r["payload"].get("kb_id") for r in results])
            ).all()

            for kb in all_kbs:
                if kb.visibility == "public" or (kb.visibility == "department" and kb.department_id == user_department_id):
                    accessible_kb_ids.add(kb.id)

            results = [r for r in results if r["payload"].get("kb_id") in accessible_kb_ids][:top_k]

        return results

    def generate_answer(
        self,
        tenant_id: int,
        kb_id: int,
        query: str,
        history: List[dict] = None,
        top_k: int = 5,
        user_department_id: int = None
    ) -> Tuple[str, List[dict], dict]:
        """
        生成回答

        Returns:
            (回答文本, 引用列表, token使用信息)
        """
        chunks = self.retrieve(tenant_id, kb_id, query, top_k=top_k, user_department_id=user_department_id)

        if not chunks:
            return "抱歉，我在知识库中没有找到与您问题相关的信息。", [], None

        citations = []
        for chunk in chunks:
            para_id = chunk["payload"].get("paragraph_id")
            doc_id = chunk["payload"].get("doc_id")
            content = chunk["payload"].get("content", "")

            doc_name = ""
            if doc_id:
                doc = self.db.query(Document).filter(Document.id == doc_id).first()
                if doc:
                    doc_name = doc.name

            citations.append({
                "paragraph_id": para_id,
                "content": content[:200] + "..." if len(content) > 200 else content,
                "score": chunk["score"],
                "document_name": doc_name
            })

        answer, token_usage = LLMModel.chat_with_rag(query, chunks, history)

        if answer is None:
            return "抱歉，AI 服务暂时不可用，请稍后重试。", [], None

        return answer, citations, token_usage

    def index_paragraph(
        self,
        tenant_id: int,
        kb_id: int,
        para_id: int,
        content: str
    ) -> bool:
        """将段落索引到向量数据库"""
        vectors = EmbeddingModel.embed_texts([content])
        if vectors is None:
            return False

        return VectorStore.upsert_vectors(
            ids=[para_id],
            vectors=vectors,
            payloads=[{
                "tenant_id": tenant_id,
                "kb_id": kb_id,
                "paragraph_id": para_id,
                "content": content
            }]
        )

    def delete_paragraph_index(self, para_id: int) -> bool:
        """删除段落索引"""
        return VectorStore.delete_by_ids([para_id])

    def delete_kb_index(self, tenant_id: int, kb_id: int) -> bool:
        """删除知识库的所有索引"""
        return VectorStore.delete_by_filter({
            "tenant_id": tenant_id,
            "kb_id": kb_id
        })
