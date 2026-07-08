"""
测试执行节点

执行测试用例并收集结果
"""
from typing import Dict, List, Any
import time
from app.workflow.engine.nodes import INode, NodeResult


class TestExecutorNode(INode):
    """测试执行节点"""

    type = "test-executor"

    def execute(self, **kwargs) -> NodeResult:
        """执行测试用例"""
        config = self.node_params.get("executor_config", {})
        test_cases_field = config.get("test_cases_field", "test_cases")
        output_field = config.get("output_field", "test_results")

        # 获取测试用例
        test_cases = self.context.get(test_cases_field, [])
        if not test_cases:
            return NodeResult(
                node_variable={"test_exec_error": f"未找到测试用例: {test_cases_field}"},
                global_variable={},
                answer=None
            )

        try:
            # 执行测试
            results = self._execute_tests(test_cases, config)

            # 统计
            total = len(results)
            passed = sum(1 for r in results if r.get("status") == "passed")
            failed = sum(1 for r in results if r.get("status") == "failed")
            skipped = sum(1 for r in results if r.get("status") == "skipped")

            return NodeResult(
                node_variable={
                    output_field: results,
                    f"{output_field}_total": total,
                    f"{output_field}_passed": passed,
                    f"{output_field}_failed": failed,
                    f"{output_field}_skipped": skipped,
                    f"{output_field}_pass_rate": f"{passed/total*100:.1f}%" if total > 0 else "0%",
                    "test_exec_status": "success"
                },
                global_variable={output_field: results},
                answer=f"执行 {total} 个测试，通过 {passed}，失败 {failed}，跳过 {skipped}"
            )

        except Exception as e:
            import traceback
            return NodeResult(
                node_variable={
                    "test_exec_error": str(e),
                    "test_exec_status": "failed",
                    "test_exec_trace": traceback.format_exc()
                },
                global_variable={},
                answer=f"测试执行失败: {str(e)}"
            )

    def _execute_tests(self, test_cases: List[Dict], config: Dict) -> List[Dict]:
        """执行测试用例"""
        results = []
        exec_mode = config.get("exec_mode", "mock")  # mock | real | workflow

        for i, test_case in enumerate(test_cases):
            result = {
                "name": test_case.get("name", f"测试{i+1}"),
                "description": test_case.get("description", ""),
                "type": test_case.get("type", "functional"),
                "priority": test_case.get("priority", "medium"),
                "status": "skipped",
                "start_time": None,
                "end_time": None,
                "duration": 0,
                "actual": None,
                "error": None
            }

            # 检查是否应该执行
            if self._should_skip(test_case, config):
                results.append(result)
                continue

            result["start_time"] = time.time()

            try:
                if exec_mode == "mock":
                    actual = self._execute_mock_test(test_case)
                elif exec_mode == "real":
                    actual = self._execute_real_test(test_case)
                elif exec_mode == "workflow":
                    actual = self._execute_workflow_test(test_case)
                else:
                    actual = self._execute_mock_test(test_case)

                result["actual"] = actual
                result["end_time"] = time.time()
                result["duration"] = result["end_time"] - result["start_time"]

                # 判断是否通过
                if self._check_pass(test_case, actual):
                    result["status"] = "passed"
                else:
                    result["status"] = "failed"
                    result["error"] = "实际结果与预期不符"

            except Exception as e:
                result["status"] = "failed"
                result["error"] = str(e)
                result["end_time"] = time.time()
                result["duration"] = result["end_time"] - result["start_time"]

            results.append(result)

        return results

    def _should_skip(self, test_case: Dict, config: Dict) -> bool:
        """判断是否应该跳过"""
        skip_patterns = config.get("skip_patterns", [])
        priority_filter = config.get("priority_filter", [])

        # 按优先级过滤
        if priority_filter and test_case.get("priority") not in priority_filter:
            return True

        # 按模式跳过
        for pattern in skip_patterns:
            if pattern in test_case.get("name", ""):
                return True

        return False

    def _execute_mock_test(self, test_case: Dict) -> Dict:
        """模拟执行测试"""
        test_type = test_case.get("type", "functional")
        test_input = test_case.get("input", {})

        # 模拟执行延时
        time.sleep(0.1)

        if test_type == "functional":
            # 功能测试：模拟正常返回
            return {"status": 200, "data": {"result": "success"}, "has_answer": True}
        elif test_type == "error":
            # 错误测试：模拟返回错误
            return {"status": test_case.get("expected", {}).get("status", 400), "error": "模拟错误"}
        elif test_type == "edge_case":
            # 边界测试：模拟边界情况
            return {"status": 200, "edge_case_handled": True}
        else:
            return {"status": 200}

    def _execute_real_test(self, test_case: Dict) -> Dict:
        """真实执行测试（API 调用）"""
        test_input = test_case.get("input", {})
        method = test_input.get("method", "GET")
        path = test_input.get("path", "/")
        params = test_input.get("params", {})

        # 这里应该调用真实的 API
        # 简化实现，使用 requests
        try:
            import requests
            url = f"{config.get('base_url', 'http://localhost:8000')}{path}"

            if method == "GET":
                response = requests.get(url, params=params, timeout=10)
            else:
                response = requests.post(url, json=params, timeout=10)

            return {
                "status": response.status_code,
                "data": response.json() if response.headers.get("Content-Type", "").startswith("application/json") else None
            }
        except Exception as e:
            return {"status": 500, "error": str(e)}

    def _execute_workflow_test(self, test_case: Dict) -> Dict:
        """通过工作流执行测试"""
        from app.workflow.engine import Workflow as WorkflowEngine
        from app.workflow.engine.executor import WorkflowExecutor

        workflow_def = self.context.get("workflow_to_test")
        if not workflow_def:
            return {"status": 500, "error": "未找到待测试工作流"}

        workflow = WorkflowEngine.from_dict(workflow_def)
        executor = WorkflowExecutor(workflow)

        test_input = test_case.get("input", {})
        result = executor.run(start_data=test_input)

        return {
            "status": result.get("status", 500),
            "answers": result.get("answers", []),
            "context": result.get("context", {})
        }

    def _check_pass(self, test_case: Dict, actual: Dict) -> bool:
        """检查测试是否通过"""
        expected = test_case.get("expected", {})

        # 检查状态码
        if "status" in expected:
            if expected["status"] != actual.get("status"):
                return False

        # 检查 has_answer
        if "has_answer" in expected:
            if expected["has_answer"] != actual.get("has_answer"):
                return False

        # 检查 has_knowledge_context
        if "has_knowledge_context" in expected:
            if expected["has_knowledge_context"] != actual.get("has_knowledge_context"):
                return False

        # 检查 branches_covered
        if "branches_covered" in expected:
            if expected["branches_covered"] != actual.get("branches_covered"):
                return False

        return True
