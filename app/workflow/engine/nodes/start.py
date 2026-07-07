"""
开始节点
"""
from app.workflow.engine.nodes import INode, NodeResult


class StartNode(INode):
    """开始节点"""

    type = "start"

    def execute(self, **kwargs) -> NodeResult:
        """开始节点只是设置上下文"""
        return NodeResult(
            node_variable={"started": True},
            global_variable={},
            answer=None
        )
