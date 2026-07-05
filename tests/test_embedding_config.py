"""
测试智谱 Embedding 配置是否正确加载
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['PYTHONIOENCODING'] = 'utf-8'

from config import settings

print(f"ZHIPU_API_KEY: {settings.ZHIPU_API_KEY[:20]}...")
print(f"ZHIPU_BASE_URL: {settings.ZHIPU_BASE_URL}")
print(f"ZHIPU_CHAT_MODEL: {settings.ZHIPU_CHAT_MODEL}")
print(f"ZHIPU_EMBEDDING_MODEL: {settings.ZHIPU_EMBEDDING_MODEL}")
print(f"ZHIPU_EMBEDDING_DIM: {settings.ZHIPU_EMBEDDING_DIM}")
print("-" * 50)

# 测试 embedding
from app.rag.vectorizer import EmbeddingModel

print("\nTesting embed_query...")
result = EmbeddingModel.embed_query("Hello world")
if result:
    print(f"SUCCESS! Vector length: {len(result)}")
    print(f"First 5 values: {result[:5]}")
else:
    print("Failed!")
