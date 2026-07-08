"""
数据清洗节点

去重、格式化、空值处理
"""
from typing import Dict, List, Any
import re
from app.workflow.engine.nodes import INode, NodeResult


class DataCleanNode(INode):
    """数据清洗节点"""

    type = "data-clean"

    def execute(self, **kwargs) -> NodeResult:
        """执行数据清洗"""
        clean_config = self.node_params.get("clean_config", {})
        input_field = clean_config.get("input_field", "fetched_data")
        output_field = clean_config.get("output_field", "cleaned_data")

        # 获取输入数据
        data = self.context.get(input_field)
        if data is None:
            return NodeResult(
                node_variable={"clean_error": f"输入字段 {input_field} 不存在"},
                global_variable={},
                answer=None
            )

        # 确保是列表
        if not isinstance(data, list):
            data = [data]

        try:
            # 执行清洗
            operations = clean_config.get("operations", [])
            cleaned = self._apply_operations(data, operations)

            return NodeResult(
                node_variable={
                    output_field: cleaned,
                    f"{output_field}_count": len(cleaned),
                    f"{output_field}_removed": len(data) - len(cleaned),
                    "clean_status": "success"
                },
                global_variable={output_field: cleaned},
                answer=None
            )

        except Exception as e:
            import traceback
            return NodeResult(
                node_variable={
                    "clean_error": str(e),
                    "clean_status": "failed",
                    "clean_trace": traceback.format_exc()
                },
                global_variable={},
                answer=None
            )

    def _apply_operations(self, data: List[Dict], operations: List[Dict]) -> List[Dict]:
        """应用清洗操作"""
        result = data

        for op in operations:
            op_type = op.get("type", "")
            op_config = op.get("config", {})

            if op_type == "dedup":
                result = self._deduplicate(result, op_config)
            elif op_type == "filter_empty":
                result = self._filter_empty(result, op_config)
            elif op_type == "format_field":
                result = self._format_field(result, op_config)
            elif op_type == "remove_field":
                result = self._remove_field(result, op_config)
            elif op_type == "rename_field":
                result = self._rename_field(result, op_config)
            elif op_type == "filter_condition":
                result = self._filter_condition(result, op_config)
            elif op_type == "regex_replace":
                result = self._regex_replace(result, op_config)

        return result

    def _deduplicate(self, data: List[Dict], config: Dict) -> List[Dict]:
        """去重"""
        key_fields = config.get("key_fields", [])  # 基于哪些字段去重
        if not key_fields:
            # 完全相同的记录去重
            seen = set()
            result = []
            for item in data:
                key = json.dumps(item, sort_keys=True, ensure_ascii=False)
                if key not in seen:
                    seen.add(key)
                    result.append(item)
        else:
            # 基于指定字段去重
            seen = set()
            result = []
            for item in data:
                key = tuple(item.get(f) for f in key_fields)
                if key not in seen:
                    seen.add(key)
                    result.append(item)
        return result

    def _filter_empty(self, data: List[Dict], config: Dict) -> List[Dict]:
        """过滤空值"""
        fields = config.get("fields", [])  # 要检查的字段
        mode = config.get("mode", "any")  # any=任一为空则删除, all=全部为空才删除

        result = []
        for item in data:
            if mode == "any":
                # 任一字段为空则跳过
                if any(not item.get(f) for f in fields):
                    continue
            else:
                # 全部字段为空才跳过
                if all(not item.get(f) for f in fields):
                    continue
            result.append(item)
        return result

    def _format_field(self, data: List[Dict], config: Dict) -> List[Dict]:
        """格式化字段"""
        field = config.get("field", "")
        format_type = config.get("format_type", "trim")  # trim | lower | upper | capitalize

        if not field:
            return data

        result = []
        for item in data:
            item = item.copy()
            value = str(item.get(field, ""))
            if format_type == "trim":
                value = value.strip()
            elif format_type == "lower":
                value = value.lower()
            elif format_type == "upper":
                value = value.upper()
            elif format_type == "capitalize":
                value = value.capitalize()
            item[field] = value
            result.append(item)
        return result

    def _remove_field(self, data: List[Dict], config: Dict) -> List[Dict]:
        """移除字段"""
        fields = config.get("fields", [])
        result = []
        for item in data:
            item = {k: v for k, v in item.items() if k not in fields}
            result.append(item)
        return result

    def _rename_field(self, data: List[Dict], config: Dict) -> List[Dict]:
        """重命名字段"""
        mapping = config.get("mapping", {})  # {"旧字段名": "新字段名"}
        result = []
        for item in data:
            item = {
                mapping.get(k, k): v for k, v in item.items()
            }
            result.append(item)
        return result

    def _filter_condition(self, data: List[Dict], config: Dict) -> List[Dict]:
        """条件过滤"""
        field = config.get("field", "")
        operator = config.get("operator", "eq")
        value = config.get("value", "")

        result = []
        for item in data:
            field_value = str(item.get(field, ""))
            if operator == "eq" and field_value == value:
                result.append(item)
            elif operator == "ne" and field_value != value:
                result.append(item)
            elif operator == "contains" and value in field_value:
                result.append(item)
            elif operator == "startswith" and field_value.startswith(value):
                result.append(item)
            elif operator == "endswith" and field_value.endswith(value):
                result.append(item)
            elif operator == "gt" and self._safe_compare(field_value, value) > 0:
                result.append(item)
            elif operator == "lt" and self._safe_compare(field_value, value) < 0:
                result.append(item)
        return result

    def _regex_replace(self, data: List[Dict], config: Dict) -> List[Dict]:
        """正则替换"""
        field = config.get("field", "")
        pattern = config.get("pattern", "")
        replacement = config.get("replacement", "")

        if not field or not pattern:
            return data

        try:
            regex = re.compile(pattern)
            result = []
            for item in data:
                item = item.copy()
                item[field] = regex.sub(replacement, str(item.get(field, "")))
                result.append(item)
            return result
        except re.error:
            return data

    def _safe_compare(self, a: str, b: str) -> int:
        """安全比较数值"""
        try:
            return float(a) - float(b)
        except (ValueError, TypeError):
            return 0


import json
