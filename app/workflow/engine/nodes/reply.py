"""
直接回复节点
"""
from app.workflow.engine.nodes import INode, NodeResult


class ReplyNode(INode):
    """直接回复节点"""

    type = "reply"

    def execute(self, **kwargs) -> NodeResult:
        """直接返回配置的回复内容"""
        content = self.node_params.get("content", "")

        # 支持变量替换
        question = self.context.get("question", "")
        content = content.replace("{question}", question)

        return NodeResult(
            node_variable={},
            global_variable={},
            answer=content
        )
