"""
LLM 决策节点

根据 LLM 智能判断走哪个分支，而非固定规则
"""
from typing import Dict, List, Optional
from app.workflow.engine.nodes import INode, NodeResult
from app.rag.llm import LLMModel


class LLmDecisionNode(INode):
    """LLM 决策节点"""

    type = "llm-decision"

    def execute(self, **kwargs) -> NodeResult:
        """执行 LLM 决策"""
        # 获取配置
        decision_prompt = self.node_params.get("decision_prompt", "")
        branches = self.node_params.get("branches", [])
        default_branch = self.node_params.get("default_branch", "")
        reasoning_mode = self.node_params.get("reasoning_mode", "fast")

        # 构建决策上下文
        context_summary = self._build_context_summary()
        branches_desc = self._build_branches_description(branches)

        # 构建完整决策 prompt
        full_prompt = self._build_decision_prompt(
            decision_prompt, context_summary, branches_desc
        )

        # 调用 LLM 决策
        decision_result = self._call_llm_decision(full_prompt, reasoning_mode)

        if decision_result is None:
            # 决策失败，使用默认分支
            return NodeResult(
                node_variable={
                    "branch_id": default_branch,
                    "branch_name": self._get_branch_name(branches, default_branch),
                    "decision_reasoning": "LLM 决策失败，使用默认分支"
                },
                global_variable={},
                answer=None
            )

        branch_id, reasoning = decision_result

        # 验证分支 ID 有效性
        if not self._validate_branch(branches, branch_id):
            branch_id = default_branch
            reasoning = f"LLM 返回的分支 '{branch_id}' 无效，使用默认分支"

        return NodeResult(
            node_variable={
                "branch_id": branch_id,
                "branch_name": self._get_branch_name(branches, branch_id),
                "decision_reasoning": reasoning
            },
            global_variable={},
            answer=None
        )

    def _build_context_summary(self) -> str:
        """构建上下文摘要"""
        # 关键上下文信息
        key_fields = [
            "question",           # 用户问题
            "intent",             # 意图识别结果
            "knowledge_context",  # 知识库检索结果
            "llm_answer",         # LLM 回复
            "search_results",     # 搜索结果
            "user_info",          # 用户信息
            "conversation_history",  # 对话历史
        ]

        summary_parts = []
        for field in key_fields:
            value = self.context.get(field)
            if value:
                # 截断过长内容
                if isinstance(value, str) and len(value) > 500:
                    value = value[:500] + "..."
                summary_parts.append(f"- {field}: {value}")

        return "\n".join(summary_parts) if summary_parts else "无额外上下文"

    def _build_branches_description(self, branches: List[Dict]) -> str:
        """构建分支描述"""
        if not branches:
            return "无可用分支"

        desc_parts = []
        for i, branch in enumerate(branches, 1):
            branch_id = branch.get("id", f"branch_{i}")
            branch_name = branch.get("name", branch_id)
            branch_desc = branch.get("description", "无描述")
            condition_hint = branch.get("condition_hint", "")

            desc = f"{i}. [{branch_id}] {branch_name}"
            if condition_hint:
                desc += f"\n   适用场景: {condition_hint}"
            desc += f"\n   说明: {branch_desc}"
            desc_parts.append(desc)

        return "\n".join(desc_parts)

    def _build_decision_prompt(
        self, decision_prompt: str, context_summary: str, branches_desc: str
    ) -> str:
        """构建完整决策 prompt"""
        template = """你是一个智能决策引擎，需要根据用户输入和上下文信息，做出最优的分支选择。

## 决策目标
{decision_prompt}

## 当前上下文信息
{context}

## 可用分支
{branches}

## 输出要求
请仔细分析上下文信息，从可用分支中选择最合适的一个。

输出格式（仅输出 JSON，不要有其他内容）：
{{
    "branch_id": "选择的分支ID",
    "reasoning": "简短决策理由（50字以内）"
}}"""

        prompt = template.format(
            decision_prompt=decision_prompt if decision_prompt else "根据用户意图和上下文，选择最合适的处理分支",
            context=context_summary,
            branches=branches_desc
        )

        return prompt

    def _call_llm_decision(self, prompt: str, reasoning_mode: str) -> Optional[tuple]:
        """
        调用 LLM 进行决策

        Returns:
            (branch_id, reasoning) 或 None
        """
        messages = [{"role": "user", "content": prompt}]

        # 尝试调用
        result, usage = LLMModel.chat(messages)

        if result is None:
            return None

        # 解析 LLM 返回结果
        try:
            import json
            import re

            # 尝试提取 JSON
            json_match = re.search(r'\{[^}]+\}', result, re.DOTALL)
            if json_match:
                decision = json.loads(json_match.group())
                branch_id = decision.get("branch_id", "")
                reasoning = decision.get("reasoning", "")
                return branch_id, reasoning

            # 如果没找到 JSON，尝试直接解析
            if ":" in result:
                parts = result.split(":", 1)
                return parts[0].strip(), parts[1].strip() if len(parts) > 1 else ""

            return None

        except (json.JSONDecodeError, Exception) as e:
            print(f"决策解析失败: {e}, result: {result}")
            return None

    def _validate_branch(self, branches: List[Dict], branch_id: str) -> bool:
        """验证分支 ID 是否有效"""
        for branch in branches:
            if branch.get("id") == branch_id:
                return True
        return False

    def _get_branch_name(self, branches: List[Dict], branch_id: str) -> str:
        """获取分支名称"""
        for branch in branches:
            if branch.get("id") == branch_id:
                return branch.get("name", branch_id)
        return branch_id
