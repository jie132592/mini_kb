"""
数据质检节点

校验规则、异常检测
"""
from typing import Dict, List, Any, Tuple
from app.workflow.engine.nodes import INode, NodeResult


class DataValidateNode(INode):
    """数据质检节点"""

    type = "data-validate"

    def execute(self, **kwargs) -> NodeResult:
        """执行数据质检"""
        validate_config = self.node_params.get("validate_config", {})
        input_field = validate_config.get("input_field", "cleaned_data")
        output_field = validate_config.get("output_field", "validated_data")

        # 获取输入数据
        data = self.context.get(input_field)
        if data is None:
            return NodeResult(
                node_variable={"validate_error": f"输入字段 {input_field} 不存在"},
                global_variable={},
                answer=None
            )

        # 确保是列表
        if not isinstance(data, list):
            data = [data]

        try:
            # 执行质检
            rules = validate_config.get("rules", [])
            passed, failed = self._validate_data(data, rules)

            # 决定是否继续（如果配置了严格模式）
            strict_mode = validate_config.get("strict_mode", False)
            status = "success" if (len(failed) == 0 or not strict_mode) else "failed"

            # 如果严格模式且有失败数据，则不输出
            output_data = passed if not (strict_mode and len(failed) > 0) else []

            return NodeResult(
                node_variable={
                    output_field: output_data,
                    f"{output_field}_passed": len(passed),
                    f"{output_field}_failed": len(failed),
                    f"{output_field}_failed_items": failed[:10],  # 只保留前10条失败记录
                    "validate_status": status
                },
                global_variable={
                    output_field: output_data,
                    "validate_passed": passed,
                    "validate_failed": failed
                },
                answer=None
            )

        except Exception as e:
            import traceback
            return NodeResult(
                node_variable={
                    "validate_error": str(e),
                    "validate_status": "failed",
                    "validate_trace": traceback.format_exc()
                },
                global_variable={},
                answer=None
            )

    def _validate_data(self, data: List[Dict], rules: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        """验证数据，返回通过和失败的列表"""
        passed = []
        failed = []

        for i, item in enumerate(data):
            item_errors = []

            for rule in rules:
                rule_type = rule.get("type", "")
                rule_config = rule.get("config", {})

                if rule_type == "required":
                    error = self._check_required(item, rule_config)
                elif rule_type == "type":
                    error = self._check_type(item, rule_config)
                elif rule_type == "range":
                    error = self._check_range(item, rule_config)
                elif rule_type == "pattern":
                    error = self._check_pattern(item, rule_config)
                elif rule_type == "custom":
                    error = self._check_custom(item, rule_config)
                elif rule_type == "unique":
                    error = self._check_unique(item, i, data, rule_config)
                else:
                    continue

                if error:
                    item_errors.append(error)

            if item_errors:
                failed.append({
                    "index": i,
                    "data": item,
                    "errors": item_errors
                })
            else:
                passed.append(item)

        return passed, failed

    def _check_required(self, item: Dict, config: Dict) -> str:
        """检查必填字段"""
        fields = config.get("fields", [])
        for field in fields:
            if not item.get(field):
                return f"字段 {field} 不能为空"
        return ""

    def _check_type(self, item: Dict, config: Dict) -> str:
        """检查字段类型"""
        field = config.get("field", "")
        expected_type = config.get("expected_type", "string")  # string | number | boolean | date

        value = item.get(field)
        if value is None:
            return ""

        if expected_type == "number":
            try:
                float(value)
            except (ValueError, TypeError):
                return f"字段 {field} 必须是数字"
        elif expected_type == "boolean":
            if not isinstance(value, bool) and value not in ("true", "false", "0", "1"):
                return f"字段 {field} 必须是布尔值"
        elif expected_type == "date":
            import re
            if not re.match(r'^\d{4}-\d{2}-\d{2}', str(value)):
                return f"字段 {field} 必须是日期格式 (YYYY-MM-DD)"

        return ""

    def _check_range(self, item: Dict, config: Dict) -> str:
        """检查数值范围"""
        field = config.get("field", "")
        min_val = config.get("min")
        max_val = config.get("max")

        value = item.get(field)
        if value is None:
            return ""

        try:
            num_value = float(value)
            if min_val is not None and num_value < float(min_val):
                return f"字段 {field} 值 {value} 小于最小值 {min_val}"
            if max_val is not None and num_value > float(max_val):
                return f"字段 {field} 值 {value} 大于最大值 {max_val}"
        except (ValueError, TypeError):
            return f"字段 {field} 必须是数字"

        return ""

    def _check_pattern(self, item: Dict, config: Dict) -> str:
        """检查正则匹配"""
        import re
        field = config.get("field", "")
        pattern = config.get("pattern", "")
        message = config.get("message", f"字段 {field} 格式不正确")

        value = item.get(field)
        if value is None:
            return ""

        if not re.match(pattern, str(value)):
            return message

        return ""

    def _check_custom(self, item: Dict, config: Dict) -> str:
        """自定义规则（通过表达式）"""
        field = config.get("field", "")
        expression = config.get("expression", "")  # 如: value > 0 and value < 100
        message = config.get("message", f"字段 {field} 不满足条件")

        if not expression:
            return ""

        value = item.get(field)
        try:
            # 安全替换
            safe_expr = expression.replace("{value}", str(value))
            # 只允许基本运算
            if not all(c in "0123456789.+-*/<>=!()and or " for c in safe_expr.lower()):
                return "表达式包含不安全字符"
            result = eval(safe_expr)
            if not result:
                return message
        except Exception:
            return f"规则检查出错: {message}"

        return ""

    def _check_unique(self, item: Dict, index: int, data: List[Dict], config: Dict) -> str:
        """检查唯一性"""
        fields = config.get("fields", [])
        if not fields:
            return ""

        # 获取当前记录的值
        current_values = tuple(item.get(f) for f in fields)

        # 与之前的记录比较
        for i, prev_item in enumerate(data[:index]):
            prev_values = tuple(prev_item.get(f) for f in fields)
            if current_values == prev_values:
                return f"与第 {i+1} 条记录重复"

        return ""
