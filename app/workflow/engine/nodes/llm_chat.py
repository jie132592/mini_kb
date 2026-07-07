"""
LLM 对话节点
"""
from typing import Dict, Any
from app.workflow.engine.nodes import INode, NodeResult
from app.rag.llm import LLMModel


class LLMChatNode(INode):
    """LLM 对话节点"""

    type = "llm-chat"

    def execute(self, **kwargs) -> NodeResult:
        """执行 LLM 对话"""
        prompt = self.node_params.get("prompt", "")
        model_name = self.node_params.get("model", None)

        # 获取上下文中的数据
        question = self.context.get("question", "")
        knowledge_context = self.context.get("knowledge_context", "")

        # 构建完整的 prompt
        full_prompt = self._build_prompt(prompt, question, knowledge_context)

        # 调用 LLM
        answer, usage = self._call_llm(full_prompt)

        if answer is None:
            return NodeResult(
                node_variable={"llm_answer": "", "llm_error": "LLM 调用失败"},
                global_variable={},
                answer="抱歉，AI 服务暂时不可用。"
            )

        return NodeResult(
            node_variable={
                "llm_answer": answer,
                "llm_usage": usage
            },
            global_variable={},
            answer=answer
        )

    def _build_prompt(self, prompt: str, question: str, knowledge_context: str) -> str:
        """构建完整 prompt"""
        prompt = prompt.replace("{question}", question)
        prompt = prompt.replace("{data}", knowledge_context)
        return prompt

    def _call_llm(self, prompt: str):
        """调用 LLM API"""
        messages = [{"role": "user", "content": prompt}]
        return LLMModel.chat(messages)
