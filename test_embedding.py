"""
测试 embedding 是否正常工作
"""
import os
os.environ['PYTHONIOENCODING'] = 'utf-8'

from config import settings
from app.rag.vectorizer import EmbeddingModel

print(f"EMBEDDING_MODEL: {settings.EMBEDDING_MODEL}")
print(f"OPENAI_API_KEY: {settings.OPENAI_API_KEY[:20]}...")
print(f"OPENAI_BASE_URL: {settings.OPENAI_BASE_URL}")

# 测试 embedding
print("\nTesting embed_query...")
result = EmbeddingModel.embed_query("Hello world")
if result:
    print(f"Success! Vector length: {len(result)}")
    print(f"First 5 values: {result[:5]}")
else:
    print("Failed!")

print("\nTesting embed_texts...")
results = EmbeddingModel.embed_texts(["Apple", "Banana", "Cat"])
if results:
    print(f"Success! Got {len(results)} vectors")
else:
    print("Failed!")