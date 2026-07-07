"""
条件分支节点
"""
from typing import Dict
from app.workflow.engine.nodes import INode, NodeResult


class ConditionNode(INode):
    """条件分支节点"""

    type = "condition"

    def execute(self, **kwargs) -> NodeResult:
        """执行条件判断"""
        branches = self.node_params.get("branches", [])
        condition_type = self.node_params.get("condition_type", "and")

        selected_branch = None

        for branch in branches:
            if self._check_branch(branch, condition_type):
                selected_branch = branch
                break

        if selected_branch:
            return NodeResult(
                node_variable={
                    "branch_id": selected_branch.get("id"),
                    "branch_name": selected_branch.get("name"),
                    "branch_result": selected_branch.get("result", "")
                },
                global_variable={},
                answer=None
            )

        return NodeResult(
            node_variable={"branch_id": None},
            global_variable={},
            answer=None
        )

    def _check_branch(self, branch: Dict, condition_type: str) -> bool:
        """检查分支条件是否满足"""
        conditions = branch.get("conditions", [])

        if not conditions:
            return True  # 无条件默认为 true

        results = []
        for cond in conditions:
            result = self._evaluate_condition(cond)
            results.append(result)

        if condition_type == "and":
            return all(results)
        else:  # or
            return any(results)

    def _evaluate_condition(self, cond: Dict) -> bool:
        """评估单个条件"""
        field = cond.get("field", "")
        operator = cond.get("operator", "eq")
        value = cond.get("value", "")

        # 从上下文获取字段值
        field_value = self.context.get(field, "")

        if operator == "eq":
            return str(field_value) == str(value)
        elif operator == "ne":
            return str(field_value) != str(value)
        elif operator == "contains":
            return str(value) in str(field_value)
        elif operator == "not_contains":
            return str(value) not in str(field_value)
        elif operator == "gt":
            try:
                return float(field_value) > float(value)
            except (ValueError, TypeError):
                return False
        elif operator == "lt":
            try:
                return float(field_value) < float(value)
            except (ValueError, TypeError):
                return False
        elif operator == "is_empty":
            return not field_value
        elif operator == "is_not_empty":
            return bool(field_value)

        return False
