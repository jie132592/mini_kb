"""
重建 Qdrant Collection - 使用正确的向量维度
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['PYTHONIOENCODING'] = 'utf-8'

from qdrant_client import QdrantClient
from qdrant_client.http import models
from config import settings

def reset_collection():
    """删除并重建 collection"""
    client = QdrantClient(
        url=settings.QDRANT_URL,
        timeout=10
    )

    collection_name = settings.QDRANT_COLLECTION
    vector_size = settings.ZHIPU_EMBEDDING_DIM

    print(f"Qdrant URL: {settings.QDRANT_URL}")
    print(f"Collection: {collection_name}")
    print(f"Vector size: {vector_size}")
    print("-" * 50)

    # 检查 collection 是否存在
    try:
        client.get_collection(collection_name)
        print(f"Collection '{collection_name}' exists.")

        # 删除旧的 collection
        client.delete_collection(collection_name)
        print(f"Deleted collection '{collection_name}'.")
    except Exception as e:
        print(f"Collection does not exist or error: {e}")

    # 创建新的 collection
    client.create_collection(
        collection_name=collection_name,
        vectors_config=models.VectorParams(
            size=vector_size,
            distance=models.Distance.COSINE
        )
    )
    print(f"Created collection '{collection_name}' with vector size {vector_size}.")

if __name__ == "__main__":
    reset_collection()