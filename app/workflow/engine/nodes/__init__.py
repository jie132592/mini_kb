"""
工作流节点基类
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, TYPE_CHECKING, Type

if TYPE_CHECKING:
    from app.workflow.engine import Workflow


class INode(ABC):
    """工作流节点抽象基类"""

    type: str = "base"

    def __init__(self, node: "Node", workflow: "Workflow", context: Dict[str, Any]):
        self.node = node
        self.workflow = workflow
        self.context = context
        self.node_params = node.properties.get("node_data", {}) if hasattr(node, 'properties') else {}
        self.status = 200
        self.err_message = ""

    @abstractmethod
    def execute(self, **kwargs) -> "NodeResult":
        """执行节点"""
        pass

    def get_details(self) -> Dict[str, Any]:
        """获取节点执行详情"""
        return {
            "type": self.type,
            "status": self.status,
            "err_message": self.err_message
        }


class NodeResult:
    """节点执行结果"""

    def __init__(
        self,
        node_variable: Dict[str, Any],
        global_variable: Dict[str, Any],
        answer: Optional[str] = None
    ):
        self.node_variable = node_variable
        self.global_variable = global_variable
        self.answer = answer

    def write_context(self, node: INode, workflow: "Workflow"):
        """将结果写入上下文"""
        if self.node_variable:
            for key, value in self.node_variable.items():
                node.context[key] = value
        if self.global_variable:
            for key, value in self.global_variable.items():
                workflow.context[key] = value
        if self.answer:
            node.context["answer"] = self.answer


# 导入具体节点实现
from app.workflow.engine.nodes.start import StartNode
from app.workflow.engine.nodes.reply import ReplyNode
from app.workflow.engine.nodes.llm_chat import LLMChatNode
from app.workflow.engine.nodes.condition import ConditionNode
from app.workflow.engine.nodes.knowledge_search import KnowledgeSearchNode
from app.workflow.engine.nodes.llm_decision import LLmDecisionNode
from app.workflow.engine.nodes.loop import LoopNode
from app.workflow.engine.nodes.subworkflow import SubWorkflowNode
from app.workflow.engine.nodes.transform import TransformNode
from app.workflow.engine.nodes.data_fetch import DataFetchNode
from app.workflow.engine.nodes.data_clean import DataCleanNode
from app.workflow.engine.nodes.data_validate import DataValidateNode
from app.workflow.engine.nodes.data_deliver import DataDeliverNode
from app.workflow.engine.nodes.test_generator import TestGeneratorNode
from app.workflow.engine.nodes.test_executor import TestExecutorNode
from app.workflow.engine.nodes.test_analyzer import TestAnalyzerNode
from app.workflow.engine.nodes.test_reporter import TestReporterNode

__all__ = [
    "INode",
    "NodeResult",
    "StartNode",
    "ReplyNode",
    "LLMChatNode",
    "ConditionNode",
    "KnowledgeSearchNode",
    "LLmDecisionNode",
    "LoopNode",
    "SubWorkflowNode",
    "TransformNode",
    "DataFetchNode",
    "DataCleanNode",
    "DataValidateNode",
    "DataDeliverNode",
    "TestGeneratorNode",
    "TestExecutorNode",
    "TestAnalyzerNode",
    "TestReporterNode"
]
