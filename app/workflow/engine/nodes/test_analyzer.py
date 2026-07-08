"""
测试结果分析节点

分析测试结果，识别异常，定位根因
"""
from typing import Dict, List, Any, Optional
from app.workflow.engine.nodes import INode, NodeResult
from app.rag.llm import LLMModel


class TestAnalyzerNode(INode):
    """测试结果分析节点"""

    type = "test-analyzer"

    def execute(self, **kwargs) -> NodeResult:
        """执行测试结果分析"""
        config = self.node_params.get("analyzer_config", {})
        test_results_field = config.get("test_results_field", "test_results")
        output_field = config.get("output_field", "analysis_result")

        # 获取测试结果
        test_results = self.context.get(test_results_field, [])
        if not test_results:
            return NodeResult(
                node_variable={"analyzer_error": f"未找到测试结果: {test_results_field}"},
                global_variable={},
                answer=None
            )

        try:
            # 分析测试结果
            analysis = self._analyze_results(test_results, config)

            return NodeResult(
                node_variable={
                    output_field: analysis,
                    "analyzer_status": "success"
                },
                global_variable={output_field: analysis},
                answer=analysis.get("summary", "分析完成")
            )

        except Exception as e:
            import traceback
            return NodeResult(
                node_variable={
                    "analyzer_error": str(e),
                    "analyzer_status": "failed",
                    "analyzer_trace": traceback.format_exc()
                },
                global_variable={},
                answer=f"测试分析失败: {str(e)}"
            )

    def _analyze_results(self, test_results: List[Dict], config: Dict) -> Dict:
        """分析测试结果"""
        # 基本统计
        total = len(test_results)
        passed = sum(1 for r in test_results if r.get("status") == "passed")
        failed = [r for r in test_results if r.get("status") == "failed"]
        skipped = sum(1 for r in test_results if r.get("status") == "skipped")

        # 失败用例分析
        failure_analysis = []
        for f in failed:
            analysis = self._analyze_failure(f, config)
            failure_analysis.append(analysis)

        # 识别模式
        patterns = self._identify_patterns(failure_analysis)

        # 生成建议
        suggestions = self._generate_suggestions(failure_analysis, patterns)

        # 构建分析报告
        analysis = {
            "summary": f"共 {total} 个测试，通过 {passed}，失败 {len(failed)}，跳过 {skipped}",
            "total": total,
            "passed": passed,
            "failed": len(failed),
            "skipped": skipped,
            "pass_rate": f"{passed/total*100:.1f}%" if total > 0 else "0%",
            "failure_details": failure_analysis,
            "patterns": patterns,
            "suggestions": suggestions,
            "severity": self._get_severity(len(failed), total)
        }

        return analysis

    def _analyze_failure(self, failure: Dict, config: Dict) -> Dict:
        """分析单个失败用例"""
        test_name = failure.get("name", "未知测试")
        test_type = failure.get("type", "functional")
        error = failure.get("error", "")
        actual = failure.get("actual", {})
        expected = {}

        # 获取原始测试用例的预期（从上下文）
        test_cases = self.context.get("test_cases", [])
        original_test = next((t for t in test_cases if t.get("name") == test_name), {})
        expected = original_test.get("expected", {})

        # 基础分析
        analysis = {
            "test_name": test_name,
            "test_type": test_type,
            "error": error,
            "expected_status": expected.get("status"),
            "actual_status": actual.get("status"),
            "likely_cause": "",
            "root_cause": "",
            "fix_suggestion": ""
        }

        # 尝试使用 LLM 进行根因分析
        use_llm = config.get("use_llm_analysis", True)
        if use_llm and error:
            llm_analysis = self._llm_analyze(test_name, error, actual, expected)
            if llm_analysis:
                analysis.update(llm_analysis)

        # 如果 LLM 分析失败或未启用，使用规则分析
        if not analysis.get("root_cause"):
            analysis.update(self._rule_based_analysis(error, actual, expected))

        return analysis

    def _llm_analyze(self, test_name: str, error: str, actual: Dict, expected: Dict) -> Optional[Dict]:
        """使用 LLM 进行根因分析"""
        prompt = f"""分析以下测试失败的根本原因：

测试名称：{test_name}
错误信息：{error}
预期结果：{expected}
实际结果：{actual}

请分析：
1. 最可能的原因是什么？
2. 需要检查哪些代码或配置？
3. 如何修复这个问题？

输出格式（JSON）：
{{
    "likely_cause": "最可能的原因",
    "root_cause": "根本原因",
    "fix_suggestion": "修复建议"
}}"""

        messages = [{"role": "user", "content": prompt}]
        result, _ = LLMModel.chat(messages)

        if not result:
            return None

        try:
            import re
            json_match = re.search(r'\{.*\}', result, re.DOTALL)
            if json_match:
                return eval(json_match.group())  # 安全：这里我们信任自己的输出格式
        except Exception:
            pass

        return None

    def _rule_based_analysis(self, error: str, actual: Dict, expected: Dict) -> Dict:
        """基于规则的分析"""
        analysis = {
            "likely_cause": "未知",
            "root_cause": "未确定",
            "fix_suggestion": "需要手动排查"
        }

        error_lower = error.lower() if error else ""

        # 根据错误信息匹配
        if "timeout" in error_lower:
            analysis = {
                "likely_cause": "请求超时",
                "root_cause": "服务响应时间过长",
                "fix_suggestion": "检查服务性能或增加超时时间"
            }
        elif "connection" in error_lower or "refused" in error_lower:
            analysis = {
                "likely_cause": "连接失败",
                "root_cause": "服务未启动或网络不通",
                "fix_suggestion": "检查服务状态和网络连接"
            }
        elif "authentication" in error_lower or "unauthorized" in error_lower:
            analysis = {
                "likely_cause": "认证失败",
                "root_cause": "Token 过期或权限不足",
                "fix_suggestion": "刷新 Token 或检查权限配置"
            }
        elif "not found" in error_lower or "404" in error_lower:
            analysis = {
                "likely_cause": "资源不存在",
                "root_cause": "请求的资源被删除或路径错误",
                "fix_suggestion": "检查资源 ID 或 API 路径"
            }
        elif "validation" in error_lower or "invalid" in error_lower:
            analysis = {
                "likely_cause": "参数验证失败",
                "root_cause": "输入参数不符合要求",
                "fix_suggestion": "检查输入参数格式和必填项"
            }

        # 根据状态码判断
        actual_status = actual.get("status")
        expected_status = expected.get("status")

        if actual_status and expected_status and actual_status != expected_status:
            if actual_status == 500:
                analysis = {
                    "likely_cause": "服务器内部错误",
                    "root_cause": "服务端代码异常",
                    "fix_suggestion": "检查服务端日志，定位异常位置"
                }
            elif actual_status == 400:
                analysis = {
                    "likely_cause": "请求参数错误",
                    "root_cause": "客户端发送了无效参数",
                    "fix_suggestion": "检查请求参数是否符合 API 规范"
                }

        return analysis

    def _identify_patterns(self, failure_analysis: List[Dict]) -> List[Dict]:
        """识别失败模式"""
        patterns = []

        # 按错误类型分组
        error_types = {}
        for f in failure_analysis:
            cause = f.get("likely_cause", "未知")
            if cause not in error_types:
                error_types[cause] = []
            error_types[cause].append(f["test_name"])

        # 识别重复模式
        for cause, tests in error_types.items():
            if len(tests) >= 2:
                patterns.append({
                    "pattern": cause,
                    "affected_tests": tests,
                    "count": len(tests),
                    "likely_shared_cause": True
                })

        return patterns

    def _generate_suggestions(self, failure_analysis: List[Dict], patterns: List[Dict]) -> List[str]:
        """生成修复建议"""
        suggestions = []

        # 基于模式的建议
        for pattern in patterns:
            cause = pattern["pattern"]
            count = pattern["count"]

            if "超时" in cause:
                suggestions.append(f"有 {count} 个测试因超时失败，建议检查服务性能或增加超时配置")
            elif "连接" in cause:
                suggestions.append(f"有 {count} 个测试因连接失败，建议检查服务状态")
            elif "认证" in cause:
                suggestions.append(f"有 {count} 个测试因认证失败，建议刷新 Token 或检查权限")
            elif "参数" in cause:
                suggestions.append(f"有 {count} 个测试因参数错误失败，建议统一参数验证逻辑")
            else:
                suggestions.append(f"有 {count} 个测试因 '{cause}' 失败，建议统一排查")

        # 基于严重程度的建议
        failed_count = len(failure_analysis)
        if failed_count > 10:
            suggestions.append("失败测试过多，建议先修复最关键的测试，再逐步覆盖")
        elif failed_count == 0:
            suggestions.append("所有测试通过，继续保持")

        return suggestions

    def _get_severity(self, failed_count: int, total: int) -> str:
        """评估严重程度"""
        if total == 0:
            return "unknown"

        fail_rate = failed_count / total

        if fail_rate >= 0.5:
            return "critical"
        elif fail_rate >= 0.2:
            return "high"
        elif fail_rate >= 0.05:
            return "medium"
        else:
            return "low"
