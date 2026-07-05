"""
调试脚本：检查PDF解析和检索
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings
from app.services.rag import DocumentParser

def test_pdf_parse(pdf_path):
    """测试PDF解析"""
    print(f"=== 测试PDF解析: {pdf_path} ===\n")

    with open(pdf_path, 'rb') as f:
        content = f.read()

    print(f"文件大小: {len(content)} bytes\n")

    # 解析PDF
    try:
        chunks = DocumentParser.parse_pdf(content)
        print(f"分块数量: {len(chunks)}\n")

        for i, chunk in enumerate(chunks):
            print(f"--- 块 {i+1} (长度: {len(chunk)}) ---")
            print(chunk[:500])
            if len(chunk) > 500:
                print("...")
            print()

        return chunks
    except Exception as e:
        print(f"PDF解析失败: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_retrieve(query, chunks):
    """测试检索"""
    print(f"=== 测试检索: '{query}' ===\n")

    if not chunks:
        print("没有分块内容，无法检索")
        return

    from app.rag.vectorizer import EmbeddingModel

    query_vector = EmbeddingModel.embed_query(query)
    if query_vector is None:
        print("Embedding失败")
        return

    print(f"查询向量维度: {len(query_vector)}\n")

    # 手动计算相似度
    from app.rag.vectorizer import EmbeddingModel

    chunk_vectors = EmbeddingModel.embed_texts(chunks)
    if chunk_vectors is None:
        print("Chunk embedding失败")
        return

    # 计算余弦相似度
    import numpy as np

    query_vec = np.array(query_vector)
    scores = []
    for i, chunk_vec in enumerate(chunk_vectors):
        chunk_vec = np.array(chunk_vec)
        # 余弦相似度
        sim = np.dot(query_vec, chunk_vec) / (np.linalg.norm(query_vec) * np.linalg.norm(chunk_vec))
        scores.append((i, sim, chunks[i][:100]))

    # 排序
    scores.sort(key=lambda x: x[1], reverse=True)

    print("Top 5 匹配结果:")
    for i, (idx, score, preview) in enumerate(scores[:5]):
        print(f"  {i+1}. [分数: {score:.4f}] {preview}...")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python debug_pdf.py <pdf文件路径>")
        sys.exit(1)

    pdf_path = sys.argv[1]
    if not os.path.exists(pdf_path):
        print(f"文件不存在: {pdf_path}")
        sys.exit(1)

    chunks = test_pdf_parse(pdf_path)

    if chunks:
        print("\n" + "="*50)
        # 测试一些查询
        queries = [
            "王杰2016年上的学校",
            "王杰的教育经历",
            "扬州工业职业技术学院",
        ]
        for q in queries:
            test_retrieve(q, chunks)
            print()