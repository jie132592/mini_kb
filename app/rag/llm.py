"""
LLM 调用模块

封装 ChatGPT / 智谱 ChatGLM 调用
"""
from typing import List, Tuple, Optional

from config import settings


class LLMModel:
    """LLM 模型"""

    _model = None

    @classmethod
    def get_model(cls, streaming: bool = False):
        """获取 LLM 模型"""
        try:
            from langchain_openai import ChatOpenAI

            if settings.ZHIPU_API_KEY:
                base_url = settings.ZHIPU_BASE_URL.rstrip('/')
                return ChatOpenAI(
                    model=settings.ZHIPU_CHAT_MODEL,
                    openai_api_key=settings.ZHIPU_API_KEY,
                    openai_api_base=base_url,
                    temperature=0.7,
                    streaming=streaming
                )
            else:
                base_url = settings.OPENAI_BASE_URL.rstrip('/')
                return ChatOpenAI(
                    model=settings.LLM_MODEL,
                    openai_api_key=settings.OPENAI_API_KEY,
                    openai_api_base=base_url,
                    temperature=0.7,
                    streaming=streaming
                )
        except Exception as e:
            print(f"Failed to load LLM model: {e}")
            return None

    @classmethod
    def chat_stream(cls, messages: List[dict]):
        """流式对话，返回生成器"""
        model = cls.get_model(streaming=True)
        if model is None:
            return None, None

        try:
            from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
            langchain_messages = []
            for msg in messages:
                if msg["role"] == "system":
                    langchain_messages.append(SystemMessage(content=msg["content"]))
                elif msg["role"] == "user":
                    langchain_messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    langchain_messages.append(AIMessage(content=msg["content"]))

            def generate():
                try:
                    for chunk in model.stream(langchain_messages):
                        content = chunk.content if hasattr(chunk, 'content') else str(chunk)
                        if content:
                            yield content
                except Exception as e:
                    print(f"Chat stream failed: {e}")
                    yield "抱歉，AI 服务暂时不可用。"

            return generate(), None
        except Exception as e:
            print(f"Chat stream failed: {e}")
            return None, None

    @classmethod
    def chat(cls, messages: List[dict]) -> Tuple[Optional[str], Optional[dict]]:
        """对话"""
        model = cls.get_model()
        if model is None:
            return None, None

        try:
            from langchain_core.messages import HumanMessage, AIMessage
            langchain_messages = []
            for msg in messages:
                if msg["role"] == "user":
                    langchain_messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    langchain_messages.append(AIMessage(content=msg["content"]))

            response = model.invoke(langchain_messages)

            usage = None
            if hasattr(response, 'usage_metadata') and response.usage_metadata:
                usage = {
                    "prompt_tokens": response.usage_metadata.get("input_tokens", 0),
                    "completion_tokens": response.usage_metadata.get("output_tokens", 0),
                    "total_tokens": response.usage_metadata.get("total_tokens", 0),
                }

            return response.content, usage
        except Exception as e:
            print(f"Chat failed: {e}")
            return None, None

    @classmethod
    def chat_with_rag(
        cls,
        query: str,
        context_chunks: List[dict],
        history: List[dict] = None
    ) -> Tuple[Optional[str], Optional[dict]]:
        """带 RAG 的对话"""
        context = "\n\n".join([
            f"【文档{i+1}】{chunk['payload']['content']}"
            for i, chunk in enumerate(context_chunks)
        ])

        system_prompt = f"""你是一个专业的知识库问答助手。根据以下参考文档，直接回答用户问题。

参考文档：
{context}

要求：
1. 直接从参考文档中提取相关信息回答用户问题
2. 如果文档中有明确答案，直接给出答案
3. 如果文档中没有相关信息，回答"抱歉，我在知识库中没有找到相关信息"
4. 回答要简洁准确，直接使用文档中的原文"""

        messages = [{"role": "system", "content": system_prompt}]

        if history:
            for msg in history[-6:]:
                messages.append({"role": msg["role"], "content": msg["content"]})

        messages.append({"role": "user", "content": query})

        return cls.chat(messages)
