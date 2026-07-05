"""
重新索引知识库文档

将所有已解析的文档段落重新索引到 Qdrant
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['PYTHONIOENCODING'] = 'utf-8'

from app import SessionLocal
from app.models import Document, Paragraph, KnowledgeBase
from app.services import RAGService
from app.rag.store import VectorStore
from config import settings

def reindex_kb(kb_id: int, tenant_id: int):
    """重新索引指定知识库的所有文档"""
    db = SessionLocal()
    try:
        # 确保 collection 存在
        VectorStore.ensure_collection()

        # 获取知识库
        kb = db.query(KnowledgeBase).filter(
            KnowledgeBase.id == kb_id,
            KnowledgeBase.tenant_id == tenant_id
        ).first()

        if not kb:
            print(f"[X] Knowledge base {kb_id} not found")
            return

        print(f"[KB] {kb.name} (ID: {kb.id})")
        print("-" * 50)

        # 获取所有文档
        docs = db.query(Document).filter(
            Document.kb_id == kb_id,
            Document.tenant_id == tenant_id,
            Document.status == 2  # 只处理已完成的文档
        ).all()

        print(f"[DOCS] Found {len(docs)} documents to reindex")

        rag_service = RAGService(db)
        total_paragraphs = 0

        for doc in docs:
            paragraphs = db.query(Paragraph).filter(
                Paragraph.doc_id == doc.id,
                Paragraph.is_active == 1
            ).all()

            if not paragraphs:
                continue

            print(f"\n  Doc: {doc.name}")
            print(f"    Paragraphs: {len(paragraphs)}")

            # 重新索引每个段落
            success_count = 0
            for para in paragraphs:
                result = rag_service.index_paragraph(
                    tenant_id=tenant_id,
                    kb_id=kb_id,
                    para_id=para.id,
                    content=para.content
                )
                if result:
                    success_count += 1

            print(f"    Indexed: {success_count}/{len(paragraphs)}")
            total_paragraphs += success_count

        print(f"\n[SUMMARY] Total paragraphs indexed: {total_paragraphs}")
        print("[OK] Reindexing completed!")

    finally:
        db.close()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python reindex_documents.py <kb_id> <tenant_id>")
        print("Example: python reindex_documents.py 2 1")
        sys.exit(1)

    kb_id = int(sys.argv[1])
    tenant_id = int(sys.argv[2])

    reindex_kb(kb_id, tenant_id)