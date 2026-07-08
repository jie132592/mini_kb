"""
数据转换节点

支持字段映射、数据格式化、表达式计算
"""
from typing import Dict, Any, List
import json
import re
from app.workflow.engine.nodes import INode, NodeResult


class TransformNode(INode):
    """数据转换节点"""

    type = "transform"

    def execute(self, **kwargs) -> NodeResult:
        """执行数据转换"""
        transforms = self.node_params.get("transforms", [])
        default_output = self.node_params.get("default_output", {})

        if not transforms:
            return NodeResult(
                node_variable={"transform_result": default_output},
                global_variable={},
                answer=None
            )

        output = {}

        for transform in transforms:
            transform_type = transform.get("type", "copy")
            source = transform.get("source", "")
            target = transform.get("target", "")
            options = transform.get("options", {})

            try:
                if transform_type == "copy":
                    # 直接复制
                    value = self._get_value(source)
                    output[target] = value

                elif transform_type == "template":
                    # 模板替换
                    template = options.get("template", "")
                    output[target] = self._apply_template(template, source)

                elif transform_type == "expression":
                    # 表达式计算
                    expression = options.get("expression", "")
                    output[target] = self._eval_expression(expression)

                elif transform_type == "json_parse":
                    # JSON 解析
                    value = self._get_value(source)
                    if value:
                        output[target] = self._parse_json(value)

                elif transform_type == "join":
                    # 字符串拼接
                    separator = options.get("separator", "")
                    sources = options.get("sources", [])
                    output[target] = separator.join([str(self._get_value(s)) for s in sources])

                elif transform_type == "split":
                    # 字符串分割
                    value = self._get_value(source)
                    separator = options.get("separator", ",")
                    output[target] = value.split(separator) if value else []

                elif transform_type == "filter":
                    # 数组过滤
                    array_source = options.get("array", "")
                    condition = options.get("condition", "")
                    output[target] = self._filter_array(array_source, condition)

                elif transform_type == "map":
                    # 数组映射
                    array_source = options.get("array", "")
                    mapping = options.get("mapping", {})
                    output[target] = self._map_array(array_source, mapping)

                elif transform_type == "default":
                    # 默认值
                    value = self._get_value(source, default=None)
                    if value is None or value == "":
                        output[target] = options.get("default_value", "")
                    else:
                        output[target] = value

            except Exception as e:
                print(f"转换失败 {transform_type}->{target}: {e}")
                output[target] = None

        return NodeResult(
            node_variable={
                "transform_result": output,
                **{f"transform_{k}": v for k, v in output.items()}
            },
            global_variable=output,
            answer=None
        )

    def _get_value(self, path: str, default: Any = "") -> Any:
        """
        从上下文获取值
        支持嵌套路径如 user.profile.name
        """
        if not path:
            return default

        # 支持 $ 前缀
        if path.startswith("$"):
            path = path[1:]

        # 支持嵌套路径
        keys = path.split(".")
        value = self.context

        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
            else:
                return default

            if value is None:
                return default

        return value if value is not None else default

    def _apply_template(self, template: str, source: str) -> str:
        """应用模板"""
        value = self._get_value(source)
        template = template.replace("{{value}}", str(value))
        return template

    def _eval_expression(self, expression: str) -> Any:
        """计算表达式（限制性）"""
        # 安全：只支持基本运算
        allowed_chars = re.compile(r'^[\d\s\+\-\*\/\.\(\)\%\$user_context]+$')

        if not allowed_chars.match(expression):
            return None

        # 替换上下文变量
        for match in re.finditer(r'\$([\w\.]+)', expression):
            var_path = match.group(1)
            value = self._get_value(var_path, 0)
            try:
                value = float(value)
            except (ValueError, TypeError):
                value = 0
            expression = expression.replace(match.group(0), str(value))

        try:
            result = eval(expression)
            return result
        except Exception:
            return None

    def _parse_json(self, value: str) -> Any:
        """解析 JSON"""
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return None

    def _filter_array(self, array_source: str, condition: str) -> List:
        """过滤数组"""
        array = self._get_value(array_source, [])
        if not isinstance(array, list):
            return []

        # 简单条件过滤：field=value
        if "=" in condition:
            field, value = condition.split("=", 1)
            return [
                item for item in array
                if str(self._get_nested_value(item, field.strip())) == value.strip()
            ]

        return array

    def _map_array(self, array_source: str, mapping: Dict) -> List:
        """映射数组"""
        array = self._get_value(array_source, [])
        if not isinstance(array, list):
            return []

        result = []
        for item in array:
            mapped = {}
            for target_key, source_key in mapping.items():
                if source_key.startswith("$"):
                    mapped[target_key] = self._get_value(source_key[1:], "")
                else:
                    mapped[target_key] = self._get_nested_value(item, source_key)
            result.append(mapped)

        return result

    def _get_nested_value(self, obj: Any, path: str) -> Any:
        """获取嵌套对象值"""
        keys = path.split(".")
        value = obj
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
            else:
                return None
        return value
