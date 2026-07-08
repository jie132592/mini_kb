"""
工作流执行器
"""
import time
from typing import Dict, Any, Optional, Type, List, Callable
from app.workflow.engine import Workflow, Node, Edge
from app.workflow.engine.nodes import NodeResult


class WorkflowExecutor:
    """工作流执行器"""

    def __init__(self, workflow: Workflow):
        self.workflow = workflow
        # 使用 workflow 的 context，这样全局变量和节点变量可以共享
        self.context: Dict[str, Any] = workflow.context
        self.node_instances: Dict[str, "INode"] = {}
        self.running_details: Dict[str, Any] = {}
        self.answers: List[str] = []
        self.rag_retriever: Optional[Callable] = None  # (tenant_id, kb_id, query, top_n, min_score) -> List[dict]

    def set_rag_retriever(self, retriever: Callable):
        """设置 RAG 检索器"""
        self.rag_retriever = retriever

    def run(self, start_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """执行工作流"""
        if start_data:
            self.context.update(start_data)
        self.context["start_time"] = time.time()

        start_node = self.workflow.get_start_node()
        if not start_node:
            return {"status": 500, "error": "未找到开始节点"}

        # 执行工作流
        self._execute_node(start_node)

        return {
            "status": 200,
            "answers": self.answers,
            "context": self.context,
            "details": self.running_details
        }

    def _preprocess_knowledge_search(self, node: Node):
        """预处理知识搜索节点 - 预检索结果"""
        if node.type != "knowledge-search":
            return

        if not self.rag_retriever:
            return

        node_data = node.properties.get("node_data", {})
        kb_id = node_data.get("kb_id")

        # 获取知识库 ID：优先使用分支对应的知识库
        current_branch = self.context.get("branch_name", "")
        branch_kb_mapping = node_data.get("branch_kb_mapping", [])
        if branch_kb_mapping and current_branch:
            for mapping in branch_kb_mapping:
                if mapping.get("branch") == current_branch and mapping.get("kb_id"):
                    kb_id = mapping.get("kb_id")
                    break

        if not kb_id:
            return

        tenant_id = self.context.get("tenant_id")
        question = self.context.get("question", "")
        top_n = node_data.get("top_n", 3)
        similarity = node_data.get("similarity", 0.6)

        if not question or not tenant_id:
            return

        try:
            results = self.rag_retriever(tenant_id, kb_id, question, top_n, similarity)
            self.context["pre_search_results"] = results
        except Exception as e:
            print(f"预检索失败: {e}")
            self.context["pre_search_results"] = []

    def _execute_node(self, node: Node):
        """执行单个节点"""
        # 知识搜索节点预处理 - 先检索再执行
        self._preprocess_knowledge_search(node)

        node_instance = self._get_node_instance(node)
        if not node_instance:
            return

        # 记录开始时间
        start_time = time.time()

        # 执行节点
        result = node_instance.execute()

        # 记录执行详情
        node_data = node.properties.get("node_data", {})
        # 如果 result 有 node_variable，也要合并进去（如 llm_usage）
        if result and result.node_variable:
            node_data = {**node_data, **result.node_variable}
        self.running_details[node.id] = {
            "type": node.type,
            "status": node_instance.status,
            "run_time": int((time.time() - start_time) * 1000),
            "err_message": node_instance.err_message,
            "node_data": node_data
        }

        # 处理结果
        if result:
            result.write_context(node_instance, self.workflow)
            if result.answer:
                self.answers.append(result.answer)

        # 执行后继节点
        if node_instance.status == 200:
            if node.type in ("condition", "llm-decision"):
                # llm-decision 返回 branch_id，condition 返回 branch_name
                branch_id = self.context.get("branch_id") or self.context.get("branch_name")
                for next_node in self.workflow.get_next_nodes(node.id, branch_id):
                    self._execute_node(next_node)
            else:
                for next_node in self.workflow.get_next_nodes(node.id):
                    self._execute_node(next_node)

    def _get_node_instance(self, node: Node) -> Optional["INode"]:
        """获取节点实例"""
        if node.id in self.node_instances:
            return self.node_instances[node.id]

        node_class = self._get_node_class(node.type)
        if not node_class:
            return None

        instance = node_class(node, self.workflow, self.context)
        self.node_instances[node.id] = instance
        return instance

    def _get_node_class(self, node_type: str) -> Optional[Type["INode"]]:
        """获取节点类型对应的类"""
        from app.workflow.engine.nodes import (
            StartNode,
            LLMChatNode,
            ConditionNode,
            ReplyNode,
            KnowledgeSearchNode,
            LLmDecisionNode,
            LoopNode,
            SubWorkflowNode,
            TransformNode,
            DataFetchNode,
            DataCleanNode,
            DataValidateNode,
            DataDeliverNode,
            TestGeneratorNode,
            TestExecutorNode,
            TestAnalyzerNode,
            TestReporterNode
        )

        node_classes = {
            "start": StartNode,
            "llm-chat": LLMChatNode,
            "condition": ConditionNode,
            "llm-decision": LLmDecisionNode,
            "loop": LoopNode,
            "sub-workflow": SubWorkflowNode,
            "transform": TransformNode,
            "reply": ReplyNode,
            "knowledge-search": KnowledgeSearchNode,
            "data-fetch": DataFetchNode,
            "data-clean": DataCleanNode,
            "data-validate": DataValidateNode,
            "data-deliver": DataDeliverNode,
            "test-generator": TestGeneratorNode,
            "test-executor": TestExecutorNode,
            "test-analyzer": TestAnalyzerNode,
            "test-reporter": TestReporterNode
        }

        return node_classes.get(node_type)
