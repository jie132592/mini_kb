"""
RAG debug script

Check documents, paragraphs and vector index status
"""
import sys
import os
os.environ['PYTHONIOENCODING'] = 'utf-8'

from app import SessionLocal
from app.models import Document, Paragraph, KnowledgeBase
from app.services import RAGService
from config import settings


def list_all_kbs():
    """List all knowledge bases"""
    db = SessionLocal()
    try:
        kbs = db.query(KnowledgeBase).all()
        print(f"[INFO] Total knowledge bases: {len(kbs)}")
        for kb in kbs:
            doc_count = db.query(Document).filter(Document.kb_id == kb.id).count()
            print(f"  - KB ID={kb.id}, Tenant={kb.tenant_id}, Name={kb.name}, Docs={doc_count}")
        return kbs
    finally:
        db.close()


def debug_kb(kb_id: int, tenant_id: int):
    """Debug specified knowledge base"""
    db = SessionLocal()
    try:
        # Check knowledge base
        kb = db.query(KnowledgeBase).filter(
            KnowledgeBase.id == kb_id,
            KnowledgeBase.tenant_id == tenant_id
        ).first()

        if not kb:
            print(f"[X] Knowledge base {kb_id} not found or no access")
            return

        print(f"[KB] Name: {kb.name} (ID: {kb.id})")
        print("-" * 50)

        # Check documents
        docs = db.query(Document).filter(
            Document.kb_id == kb_id,
            Document.tenant_id == tenant_id
        ).all()

        print(f"[DOCS] Count: {len(docs)}")

        for doc in docs:
            status_map = {0: "Pending", 1: "Processing", 2: "Done", 3: "Failed"}
            status_str = status_map.get(doc.status, "Unknown")

            print(f"\n  Doc: {doc.name}")
            print(f"    Status: {status_str}")
            print(f"    Char length: {doc.char_length}")
            print(f"    Content length: {len(doc.content) if doc.content else 0}")
            print(f"    Has raw_content: {'Yes' if doc.raw_content else 'No'}")

            # Check paragraphs
            paragraphs = db.query(Paragraph).filter(
                Paragraph.doc_id == doc.id,
                Paragraph.is_active == 1
            ).all()

            print(f"    Paragraphs: {len(paragraphs)}")

            if paragraphs:
                print(f"    First 3 paragraphs:")
                for i, p in enumerate(paragraphs[:3]):
                    content_preview = p.content[:100] + "..." if len(p.content) > 100 else p.content
                    print(f"      [{i+1}] {content_preview}")

        # Test retrieval
        print("\n" + "=" * 50)
        print("[SEARCH] Testing query: 'Zhang San Jiu height'")
        print("-" * 50)

        rag_service = RAGService(db)
        results = rag_service.retrieve(
            tenant_id=tenant_id,
            kb_id=kb_id,
            query="Zhang San Jiu height",
            top_k=5,
            min_score=0.0  # Set to 0 to see all results
        )

        print(f"Found {len(results)} results")

        for i, r in enumerate(results):
            content = r["payload"].get("content", "")
            preview = content[:100] + "..." if len(content) > 100 else content
            print(f"\n  Result {i+1}:")
            print(f"    Score: {r['score']:.4f}")
            print(f"    Content: {preview}")

    finally:
        db.close()


if __name__ == "__main__":
    if len(sys.argv) == 1:
        # List all KBs
        list_all_kbs()
    elif len(sys.argv) < 3:
        print("Usage: python debug_rag.py [kb_id tenant_id]")
        print("  List all KBs: python debug_rag.py")
        print("  Debug specific KB: python debug_rag.py <kb_id> <tenant_id>")
        print("Example: python debug_rag.py 1 1")
        sys.exit(1)
    else:
        kb_id = int(sys.argv[1])
        tenant_id = int(sys.argv[2])
        debug_kb(kb_id, tenant_id)