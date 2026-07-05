"""
直接测试智谱 API
"""
import os
os.environ['PYTHONIOENCODING'] = 'utf-8'

import httpx
from config import settings

# 修复 URL 末尾斜杠问题
base_url = settings.OPENAI_BASE_URL.rstrip('/')
api_key = settings.OPENAI_API_KEY

print(f"API Key: {api_key}")
print(f"Base URL: {base_url}")

# 测试智谱 embedding API
url = f"{base_url}/embeddings"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}
data = {
    "model": settings.EMBEDDING_MODEL,
    "input": "Hello world"
}

print(f"\nRequest URL: {url}")
print(f"Request data: {data}")

try:
    response = httpx.post(url, headers=headers, json=data, timeout=30)
    print(f"\nStatus: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")