"""
知识库搜索节点
"""
from typing import Dict, Any, List
from app.workflow.engine.nodes import INode, NodeResult


class KnowledgeSearchNode(INode):
    """知识库搜索节点"""

    type = "knowledge-search"

    def execute(self, **kwargs) -> NodeResult:
        """执行知识库搜索"""
        top_n = self.node_params.get("top_n", 3)
        similarity = self.node_params.get("similarity", 0.6)

        question = self.context.get("question", "")
        current_branch = self.context.get("branch_name", "")

        # 获取知识库 ID：优先使用分支对应的知识库
        kb_id = self.node_params.get("kb_id")
        branch_kb_mapping = self.node_params.get("branch_kb_mapping", [])
        if branch_kb_mapping and current_branch:
            for mapping in branch_kb_mapping:
                if mapping.get("branch") == current_branch and mapping.get("kb_id"):
                    kb_id = mapping.get("kb_id")
                    break

        # 检查是否已有预检索的结果
        pre_results = self.context.get("pre_search_results")
        if pre_results:
            results = pre_results[:top_n]
        else:
            # 动态检索（需要外部提供检索能力）
            results = self._do_search(question, top_n, similarity)

        # 格式化结果
        context = self._format_results(results)

        return NodeResult(
            node_variable={
                "knowledge_context": context,
                "knowledge_results": results,
                "used_kb_id": kb_id,
                "used_branch": current_branch
            },
            global_variable={},
            answer=None
        )

    def _do_search(self, query: str, top_n: int, similarity: float) -> List[Dict]:
        """执行搜索（需要外部配置）"""
        # 如果没有预检索结果且没有外部检索器，返回空
        # 实际使用时应该在执行前通过 pre_search_results 传入
        return []

    def _format_results(self, results: List[Dict]) -> str:
        """格式化搜索结果"""
        if not results:
            return "未找到相关信息"

        formatted_parts = []
        for i, r in enumerate(results, 1):
            if isinstance(r, dict):
                content = r.get("payload", {}).get("content", "") or r.get("content", "")
                score = r.get("score", 0)
                formatted_parts.append(f"【文档{i}】(相似度: {score:.2f})\n{content}")
            else:
                formatted_parts.append(f"【文档{i}】\n{r}")

        return "\n\n".join(formatted_parts)
