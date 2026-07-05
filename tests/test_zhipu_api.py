"""
测试智谱 API - 使用正确的配置
"""
import os
os.environ['PYTHONIOENCODING'] = 'utf-8'

import httpx

# 正确的智谱配置
API_KEY = "2923270741cc41f3916a290727c9fd8a.QDZc13oSnE9ObQQB"
BASE_URL = "https://open.bigmodel.cn/api/paas/v4/"
CHAT_MODEL = "ZHIPU/GLM-5.2"
EMBEDDING_MODEL = "embedding-2"

print(f"API Key: {API_KEY}")
print(f"Base URL: {BASE_URL}")
print(f"Chat Model: {CHAT_MODEL}")
print(f"Embedding Model: {EMBEDDING_MODEL}")
print("-" * 50)

# 测试 chat completions
print("\n[Test 1] Testing Chat Completions:")
url = f"{BASE_URL}chat/completions"
headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}
chat_data = {
    "model": CHAT_MODEL,
    "messages": [{"role": "user", "content": "Hello"}],
    "max_tokens": 20
}

try:
    response = httpx.post(url, headers=headers, json=chat_data, timeout=30)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:400]}")

    if response.status_code == 200:
        print("SUCCESS! Chat API works.")
except Exception as e:
    print(f"Error: {e}")

# 测试 embeddings
print("\n[Test 2] Testing Embeddings:")
url2 = f"{BASE_URL}embeddings"
embed_data = {
    "model": EMBEDDING_MODEL,
    "input": "Hello world"
}

try:
    response2 = httpx.post(url2, headers=headers, json=embed_data, timeout=30)
    print(f"Status: {response2.status_code}")
    print(f"Response: {response2.text[:400]}")

    if response2.status_code == 200:
        result = response2.json()
        if "data" in result and len(result["data"]) > 0:
            embedding = result["data"][0]["embedding"]
            print(f"\nEmbedding length: {len(embedding)}")
            print(f"First 5 values: {embedding[:5]}")
            print("SUCCESS! Embedding API works.")
except Exception as e:
    print(f"Error: {e}")
