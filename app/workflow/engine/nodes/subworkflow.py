"""
子工作流节点

调用其他工作流作为子流程
"""
from typing import Dict, Optional
from app.workflow.engine.nodes import INode, NodeResult


class SubWorkflowNode(INode):
    """子工作流节点"""

    type = "sub-workflow"

    def execute(self, **kwargs) -> NodeResult:
        """执行子工作流"""
        subworkflow_app_id = self.node_params.get("subworkflow_app_id")
        input_mapping = self.node_params.get("input_mapping", {})
        wait_for_result = self.node_params.get("wait_for_result", True)

        if not subworkflow_app_id:
            return NodeResult(
                node_variable={"subworkflow_error": "未指定子工作流"},
                global_variable={},
                answer=None
            )

        # 准备子工作流输入数据
        subworkflow_input = self._prepare_input(input_mapping)

        # 执行子工作流
        result = self._execute_subworkflow(subworkflow_app_id, subworkflow_input, wait_for_result)

        if result is None:
            return NodeResult(
                node_variable={"subworkflow_error": "子工作流执行失败"},
                global_variable={},
                answer=None
            )

        # 处理子工作流结果
        return self._process_result(result)

    def _prepare_input(self, input_mapping: Dict) -> Dict:
        """准备子工作流输入数据"""
        input_data = {}

        for target_key, source in input_mapping.items():
            if isinstance(source, str) and source.startswith("$"):
                # 从上下文获取值，如 $question -> self.context["question"]
                context_key = source[1:]
                input_data[target_key] = self.context.get(context_key, "")
            else:
                input_data[target_key] = source

        # 默认传递关键字段
        if "question" not in input_data:
            input_data["question"] = self.context.get("question", "")
        if "tenant_id" not in input_data:
            input_data["tenant_id"] = self.context.get("tenant_id")

        return input_data

    def _execute_subworkflow(
        self, subworkflow_app_id: int, input_data: Dict, wait_for_result: bool
    ) -> Optional[Dict]:
        """执行子工作流"""
        try:
            from app.workflow.engine import Workflow as WorkflowEngine
            from app.workflow.engine.executor import WorkflowExecutor
            from app.workflow.models import WorkflowApplication
            from app.services import get_db

            db = next(get_db())

            # 获取子工作流应用
            app = db.query(WorkflowApplication).filter(
                WorkflowApplication.id == subworkflow_app_id
            ).first()

            if not app:
                print(f"子工作流应用不存在: {subworkflow_app_id}")
                return None

            # 获取工作流定义
            workflow_def = app.work_flow
            if not workflow_def:
                print(f"子工作流未配置: {subworkflow_app_id}")
                return None

            # 解析工作流定义
            if isinstance(workflow_def, str):
                import json
                workflow_def = json.loads(workflow_def)

            # 创建工作流引擎
            workflow_engine = WorkflowEngine.from_dict(workflow_def)

            # 创建执行器
            executor = WorkflowExecutor(workflow_engine)

            # 设置 RAG 检索器
            if self.context.get("rag_retriever"):
                executor.set_rag_retriever(self.context["rag_retriever"])

            # 执行工作流
            result = executor.run(start_data=input_data)

            return result

        except Exception as e:
            print(f"子工作流执行失败: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _process_result(self, result: Dict) -> NodeResult:
        """处理子工作流结果"""
        status = result.get("status", 500)
        answers = result.get("answers", [])
        context = result.get("context", {})

        # 将子工作流输出写入上下文
        node_variable = {
            "subworkflow_status": status,
            "subworkflow_answers": answers,
            "subworkflow_context": context
        }

        # 取最后一个 answer
        answer = answers[-1] if answers else None

        if status != 200:
            node_variable["subworkflow_error"] = result.get("error", "子工作流执行失败")

        return NodeResult(
            node_variable=node_variable,
            global_variable={},
            answer=answer
        )
