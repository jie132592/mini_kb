"""
向量存储模块

封装 Qdrant 客户端操作
"""
from typing import List, Optional

from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.exceptions import UnexpectedResponse

from config import settings


class VectorStore:
    """向量存储（Qdrant）"""

    _client: Optional[QdrantClient] = None

    @classmethod
    def get_client(cls) -> QdrantClient:
        """获取 Qdrant 客户端（单例）"""
        if cls._client is None:
            cls._client = QdrantClient(
                url=settings.QDRANT_URL,
                timeout=10
            )
        return cls._client

    @classmethod
    def ensure_collection(cls) -> None:
        """确保 collection 存在"""
        client = cls.get_client()
        try:
            client.get_collection(settings.QDRANT_COLLECTION)
        except (UnexpectedResponse, Exception):
            vector_size = settings.ZHIPU_EMBEDDING_DIM if settings.ZHIPU_API_KEY else 1536
            client.create_collection(
                collection_name=settings.QDRANT_COLLECTION,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE
                )
            )

    @classmethod
    def upsert_vectors(
        cls,
        ids: List[int],
        vectors: List[List[float]],
        payloads: List[dict]
    ) -> bool:
        """插入或更新向量"""
        try:
            client = cls.get_client()
            cls.ensure_collection()
            client.upsert(
                collection_name=settings.QDRANT_COLLECTION,
                points=[
                    models.PointStruct(
                        id=point_id,
                        vector=vector,
                        payload=payload
                    )
                    for point_id, vector, payload in zip(ids, vectors, payloads)
                ]
            )
            return True
        except Exception as e:
            print(f"Upsert vectors failed: {e}")
            return False

    @classmethod
    def search(
        cls,
        query_vector: List[float],
        top_k: int = 5,
        filter_conditions: dict = None
    ) -> List[dict]:
        """搜索向量"""
        try:
            client = cls.get_client()

            filter_obj = None
            if filter_conditions:
                must = []
                for key, value in filter_conditions.items():
                    must.append(models.FieldCondition(
                        key=key,
                        match=models.MatchValue(value=value)
                    ))
                filter_obj = models.Filter(must=must)

            results = client.query_points(
                collection_name=settings.QDRANT_COLLECTION,
                query=query_vector,
                limit=top_k,
                query_filter=filter_obj
            )

            return [
                {
                    "id": hit.id,
                    "score": hit.score,
                    "payload": hit.payload
                }
                for hit in results.points
            ]
        except Exception as e:
            print(f"Search failed: {e}")
            return []

    @classmethod
    def delete_by_ids(cls, ids: List[int]) -> bool:
        """删除向量"""
        try:
            client = cls.get_client()
            client.delete(
                collection_name=settings.QDRANT_COLLECTION,
                points_selector=models.PointIdsList(points=ids)
            )
            return True
        except Exception as e:
            print(f"Delete vectors failed: {e}")
            return False

    @classmethod
    def delete_by_filter(cls, filter_conditions: dict) -> bool:
        """根据条件删除向量"""
        try:
            client = cls.get_client()
            must = []
            for key, value in filter_conditions.items():
                must.append(models.FieldCondition(
                    key=key,
                    match=models.MatchValue(value=value)
                ))
            client.delete(
                collection_name=settings.QDRANT_COLLECTION,
                points_selector=models.FilterSelector(
                    filter=models.Filter(must=must)
                )
            )
            return True
        except Exception as e:
            print(f"Delete vectors by filter failed: {e}")
            return False
