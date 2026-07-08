"""
测试用例生成节点

基于工作流或代码自动生成测试用例
"""
from typing import Dict, List, Any
import json
from app.workflow.engine.nodes import INode, NodeResult
from app.rag.llm import LLMModel


class TestGeneratorNode(INode):
    """测试用例生成节点"""

    type = "test-generator"

    def execute(self, **kwargs) -> NodeResult:
        """执行测试用例生成"""
        config = self.node_params.get("test_config", {})
        target_type = config.get("target_type", "workflow")  # workflow | api | function
        target_content = config.get("target_content", {})
        output_field = config.get("output_field", "test_cases")

        try:
            if target_type == "workflow":
                test_cases = self._generate_workflow_tests(target_content)
            elif target_type == "api":
                test_cases = self._generate_api_tests(target_content)
            elif target_type == "llm":
                test_cases = self._generate_from_description(target_content)
            else:
                return NodeResult(
                    node_variable={"test_gen_error": f"不支持的目标类型: {target_type}"},
                    global_variable={},
                    answer=None
                )

            # 限制生成的测试用例数量
            max_cases = config.get("max_cases", 20)
            test_cases = test_cases[:max_cases]

            return NodeResult(
                node_variable={
                    output_field: test_cases,
                    f"{output_field}_count": len(test_cases),
                    "test_gen_status": "success"
                },
                global_variable={output_field: test_cases},
                answer=f"生成 {len(test_cases)} 个测试用例"
            )

        except Exception as e:
            import traceback
            return NodeResult(
                node_variable={
                    "test_gen_error": str(e),
                    "test_gen_status": "failed",
                    "test_gen_trace": traceback.format_exc()
                },
                global_variable={},
                answer=f"测试用例生成失败: {str(e)}"
            )

    def _generate_workflow_tests(self, workflow_def: Dict) -> List[Dict]:
        """基于工作流定义生成测试用例"""
        workflow_name = workflow_def.get("name", "未命名工作流")
        nodes = workflow_def.get("nodes", [])

        # 分析工作流结构
        node_types = [n.get("type") for n in nodes]
        node_count = len(nodes)

        # 生成基础测试用例
        test_cases = [
            {
                "name": f"{workflow_name} - 正常流程",
                "description": "验证工作流正常执行路径",
                "type": "functional",
                "priority": "high",
                "input": {"question": "测试问题", "tenant_id": 1},
                "expected": {"status": 200, "has_answer": True}
            },
            {
                "name": f"{workflow_name} - 空输入",
                "description": "验证空输入的处理",
                "type": "edge_case",
                "priority": "medium",
                "input": {"question": "", "tenant_id": 1},
                "expected": {"status": 200, "has_answer": False}
            },
            {
                "name": f"{workflow_name} - 异常租户",
                "description": "验证无效租户的处理",
                "type": "error",
                "priority": "medium",
                "input": {"question": "测试", "tenant_id": 99999},
                "expected": {"status": 400}
            }
        ]

        # 如果有条件分支，生成路径覆盖测试
        if "condition" in node_types or "llm-decision" in node_types:
            test_cases.append({
                "name": f"{workflow_name} - 分支覆盖",
                "description": "测试所有条件分支",
                "type": "path_coverage",
                "priority": "high",
                "input": {"question": "条件测试", "tenant_id": 1},
                "expected": {"status": 200, "branches_covered": True}
            })

        # 如果有知识库搜索，生成检索测试
        if "knowledge-search" in node_types:
            test_cases.append({
                "name": f"{workflow_name} - 知识库检索",
                "description": "验证知识库检索功能",
                "type": "functional",
                "priority": "high",
                "input": {"question": "知识库相关问题", "tenant_id": 1},
                "expected": {"status": 200, "has_knowledge_context": True}
            })

        # 如果有循环节点，生成循环测试
        if "loop" in node_types:
            test_cases.append({
                "name": f"{workflow_name} - 循环边界",
                "description": "测试循环次数边界",
                "type": "edge_case",
                "priority": "low",
                "input": {"question": "循环测试", "tenant_id": 1},
                "expected": {"status": 200, "loop_completed": True}
            })

        return test_cases

    def _generate_api_tests(self, api_def: Dict) -> List[Dict]:
        """基于 API 定义生成测试用例"""
        api_name = api_def.get("name", "未命名API")
        endpoints = api_def.get("endpoints", [])

        test_cases = []

        for endpoint in endpoints:
            method = endpoint.get("method", "GET")
            path = endpoint.get("path", "/")
            params = endpoint.get("params", {})

            # 正常请求测试
            test_cases.append({
                "name": f"{api_name} - {method} {path} 正常",
                "description": f"测试 {method} {path} 正常请求",
                "type": "functional",
                "priority": "high",
                "input": {
                    "method": method,
                    "path": path,
                    "params": {k: "test_value" for k in params.keys()}
                },
                "expected": {"status": 200}
            })

            # 参数缺失测试
            if params:
                test_cases.append({
                    "name": f"{api_name} - {method} {path} 参数缺失",
                    "description": "测试必填参数缺失",
                    "type": "error",
                    "priority": "medium",
                    "input": {
                        "method": method,
                        "path": path,
                        "params": {}
                    },
                    "expected": {"status": 400}
                })

        return test_cases

    def _generate_from_description(self, description: Dict) -> List[Dict]:
        """基于自然语言描述生成测试用例（使用 LLM）"""
        desc_text = description.get("text", "")
        context = description.get("context", "")

        if not desc_text:
            return []

        # 构建 prompt
        prompt = f"""你是一个测试工程师，需要根据以下描述生成测试用例。

描述：{desc_text}

上下文信息：
{context}

请生成 5-10 个测试用例，格式为 JSON 数组，每个测试用例包含：
- name: 测试名称
- description: 测试描述
- type: 测试类型 (functional/error/edge_case)
- priority: 优先级 (high/medium/low)
- input: 输入数据
- expected: 预期结果

只输出 JSON 数组，不要有其他内容。"""

        messages = [{"role": "user", "content": prompt}]
        result, _ = LLMModel.chat(messages)

        if not result:
            return []

        # 解析 JSON
        try:
            import re
            json_match = re.search(r'\[.*\]', result, re.DOTALL)
            if json_match:
                test_cases = json.loads(json_match.group())
                return test_cases
        except json.JSONDecodeError:
            pass

        return []
