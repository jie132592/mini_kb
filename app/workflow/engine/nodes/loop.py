"""
循环节点

支持固定次数循环和条件循环
"""
from typing import Dict, List, Optional
from app.workflow.engine.nodes import INode, NodeResult


class LoopNode(INode):
    """循环节点"""

    type = "loop"

    # 最大循环次数，防止死循环
    MAX_LOOP_COUNT = 100

    def execute(self, **kwargs) -> NodeResult:
        """执行循环"""
        loop_config = self.node_params.get("loop_config", {})
        loop_type = loop_config.get("type", "count")  # count | condition
        max_iterations = loop_config.get("max_iterations", 10)

        # 获取循环体节点（需要预先连接）
        loop_body_nodes = self._get_loop_body_nodes()
        if not loop_body_nodes:
            return NodeResult(
                node_variable={"loop_result": "无可执行的循环体"},
                global_variable={},
                answer=None
            )

        # 限制最大循环次数
        max_iterations = min(max_iterations, self.MAX_LOOP_COUNT)

        iteration_results = []

        if loop_type == "count":
            # 固定次数循环
            iteration_results = self._execute_count_loop(loop_body_nodes, max_iterations)
        else:
            # 条件循环
            condition_field = loop_config.get("condition_field", "")
            condition_operator = loop_config.get("condition_operator", "neq")
            condition_value = loop_config.get("condition_value", "")
            iteration_results = self._execute_condition_loop(
                loop_body_nodes, condition_field, condition_operator, condition_value, max_iterations
            )

        # 汇总循环结果
        total_iterations = len(iteration_results)
        success_iterations = sum(1 for r in iteration_results if r.get("status") == 200)
        failed_iterations = total_iterations - success_iterations

        return NodeResult(
            node_variable={
                "loop_iterations": total_iterations,
                "loop_success": success_iterations,
                "loop_failed": failed_iterations,
                "loop_results": iteration_results[-1] if iteration_results else None
            },
            global_variable={},
            answer=None
        )

    def _get_loop_body_nodes(self) -> List:
        """获取循环体内的节点"""
        # 从 workflow 获取当前节点的后继节点（循环体入口）
        from app.workflow.engine import Workflow
        next_nodes = self.workflow.get_next_nodes(self.node.id)
        return next_nodes

    def _execute_count_loop(self, loop_body_nodes: List, max_iterations: int) -> List[Dict]:
        """执行固定次数循环"""
        results = []

        for i in range(max_iterations):
            # 设置当前迭代上下文
            self.context[f"loop_index"] = i
            self.context[f"loop_iteration"] = i + 1

            # 执行循环体
            iteration_result = self._execute_loop_body(loop_body_nodes, i)
            results.append(iteration_result)

            # 检查是否提前退出
            if iteration_result.get("early_exit"):
                break

        return results

    def _execute_condition_loop(
        self,
        loop_body_nodes: List,
        condition_field: str,
        condition_operator: str,
        condition_value: str,
        max_iterations: int
    ) -> List[Dict]:
        """执行条件循环"""
        results = []

        for i in range(max_iterations):
            # 设置当前迭代上下文
            self.context[f"loop_index"] = i
            self.context[f"loop_iteration"] = i + 1

            # 执行循环体
            iteration_result = self._execute_loop_body(loop_body_nodes, i)
            results.append(iteration_result)

            # 检查退出条件
            if self._check_exit_condition(condition_field, condition_operator, condition_value):
                self.context["loop_early_exit_reason"] = f"条件满足，退出循环"
                break

            # 检查是否提前退出
            if iteration_result.get("early_exit"):
                break

        return results

    def _execute_loop_body(self, loop_body_nodes: List, iteration: int) -> Dict:
        """执行单次循环体"""
        from app.workflow.engine.executor import WorkflowExecutor

        result = {
            "iteration": iteration,
            "status": 200,
            "early_exit": False,
            "node_results": []
        }

        for node in loop_body_nodes:
            # 创建临时 executor 执行单个节点
            executor = WorkflowExecutor(self.workflow)
            executor.context = self.context
            executor._execute_node(node)

            # 收集节点执行结果
            if node.id in executor.running_details:
                result["node_results"].append(executor.running_details[node.id])

            # 检查节点执行状态
            node_status = executor.running_details.get(node.id, {}).get("status", 200)
            if node_status != 200:
                result["status"] = node_status
                result["early_exit"] = True
                break

            # 检查是否手动标记提前退出
            if self.context.get("loop_break"):
                result["early_exit"] = True
                self.context.pop("loop_break", None)
                break

        return result

    def _check_exit_condition(
        self, condition_field: str, condition_operator: str, condition_value: str
    ) -> bool:
        """检查退出条件"""
        if not condition_field:
            return False

        field_value = self.context.get(condition_field, "")

        if condition_operator == "eq":
            return str(field_value) == str(condition_value)
        elif condition_operator == "neq":
            return str(field_value) != str(condition_value)
        elif condition_operator == "gt":
            try:
                return float(field_value) > float(condition_value)
            except (ValueError, TypeError):
                return False
        elif condition_operator == "lt":
            try:
                return float(field_value) < float(condition_value)
            except (ValueError, TypeError):
                return False
        elif condition_operator == "contains":
            return str(condition_value) in str(field_value)
        elif condition_operator == "is_empty":
            return not field_value
        elif condition_operator == "is_not_empty":
            return bool(field_value)

        return False
