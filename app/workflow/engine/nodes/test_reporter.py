"""
测试报告生成节点

生成测试报告，支持多种格式
"""
from typing import Dict, List, Any
from datetime import datetime
import json
from app.workflow.engine.nodes import INode, NodeResult


class TestReporterNode(INode):
    """测试报告生成节点"""

    type = "test-reporter"

    def execute(self, **kwargs) -> NodeResult:
        """生成测试报告"""
        config = self.node_params.get("reporter_config", {})
        test_results_field = config.get("test_results_field", "test_results")
        analysis_field = config.get("analysis_field", "analysis_result")
        output_field = config.get("output_field", "test_report")
        format_type = config.get("format", "json")  # json | html | markdown

        # 获取测试结果和分析
        test_results = self.context.get(test_results_field, [])
        analysis = self.context.get(analysis_field, {})

        if not test_results:
            return NodeResult(
                node_variable={"reporter_error": f"未找到测试结果: {test_results_field}"},
                global_variable={},
                answer=None
            )

        try:
            # 生成报告
            if format_type == "json":
                report = self._generate_json_report(test_results, analysis, config)
            elif format_type == "html":
                report = self._generate_html_report(test_results, analysis, config)
            elif format_type == "markdown":
                report = self._generate_markdown_report(test_results, analysis, config)
            else:
                report = self._generate_json_report(test_results, analysis, config)

            # 保存报告
            report_path = self._save_report(report, format_type, config)

            return NodeResult(
                node_variable={
                    output_field: report,
                    "report_path": report_path,
                    "report_format": format_type,
                    "reporter_status": "success"
                },
                global_variable={output_field: report},
                answer=f"测试报告已生成：{report_path}"
            )

        except Exception as e:
            import traceback
            return NodeResult(
                node_variable={
                    "reporter_error": str(e),
                    "reporter_status": "failed",
                    "reporter_trace": traceback.format_exc()
                },
                global_variable={},
                answer=f"报告生成失败: {str(e)}"
            )

    def _generate_json_report(self, test_results: List[Dict], analysis: Dict, config: Dict) -> Dict:
        """生成 JSON 报告"""
        report = {
            "report_info": {
                "generated_at": datetime.now().isoformat(),
                "generator": "CI/CD Test Agent",
                "version": "1.0"
            },
            "summary": {
                "total": analysis.get("total", len(test_results)),
                "passed": analysis.get("passed", 0),
                "failed": analysis.get("failed", 0),
                "skipped": analysis.get("skipped", 0),
                "pass_rate": analysis.get("pass_rate", "0%"),
                "severity": analysis.get("severity", "unknown")
            },
            "test_results": test_results,
            "analysis": {
                "failure_details": analysis.get("failure_details", []),
                "patterns": analysis.get("patterns", []),
                "suggestions": analysis.get("suggestions", [])
            }
        }

        return report

    def _generate_html_report(self, test_results: List[Dict], analysis: Dict, config: Dict) -> str:
        """生成 HTML 报告"""
        passed = analysis.get("passed", 0)
        failed = analysis.get("failed", 0)
        skipped = analysis.get("skipped", 0)
        total = analysis.get("total", len(test_results))
        pass_rate = analysis.get("pass_rate", "0%")
        severity = analysis.get("severity", "unknown")

        # 状态颜色
        severity_color = {
            "critical": "#dc3545",
            "high": "#fd7e14",
            "medium": "#ffc107",
            "low": "#28a745",
            "unknown": "#6c757d"
        }.get(severity, "#6c757d")

        # 生成失败详情行
        failure_rows = ""
        for failure in analysis.get("failure_details", []):
            failure_rows += f"""
            <tr style="background-color: #fff5f5;">
                <td>{failure.get('test_name', '')}</td>
                <td>{failure.get('test_type', '')}</td>
                <td style="color: #dc3545;">{failure.get('error', '')}</td>
                <td>{failure.get('likely_cause', '')}</td>
                <td>{failure.get('fix_suggestion', '')}</td>
            </tr>
            """

        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>测试报告 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background: #343a40; color: white; padding: 20px; border-radius: 5px; }}
        .summary {{ display: flex; gap: 20px; margin: 20px 0; }}
        .summary-card {{ flex: 1; padding: 20px; border-radius: 5px; background: #f8f9fa; text-align: center; }}
        .summary-card.passed {{ border-left: 4px solid #28a745; }}
        .summary-card.failed {{ border-left: 4px solid #dc3545; }}
        .summary-card.skipped {{ border-left: 4px solid #ffc107; }}
        .summary-card .number {{ font-size: 36px; font-weight: bold; }}
        .severity {{ padding: 5px 15px; border-radius: 3px; color: white; background: {severity_color}; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
        th {{ background: #e9ecef; padding: 12px; text-align: left; }}
        td {{ padding: 10px; border-bottom: 1px solid #dee2e6; }}
        .suggestions {{ background: #e7f3ff; padding: 15px; border-radius: 5px; margin-top: 20px; }}
        .suggestions li {{ margin: 5px 0; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>CI/CD 自动化测试报告</h1>
        <p>生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p>严重程度：<span class="severity">{severity.upper()}</span></p>
    </div>

    <div class="summary">
        <div class="summary-card passed">
            <div class="number" style="color: #28a745;">{passed}</div>
            <div>通过</div>
        </div>
        <div class="summary-card failed">
            <div class="number" style="color: #dc3545;">{failed}</div>
            <div>失败</div>
        </div>
        <div class="summary-card skipped">
            <div class="number" style="color: #ffc107;">{skipped}</div>
            <div>跳过</div>
        </div>
        <div class="summary-card">
            <div class="number">{pass_rate}</div>
            <div>通过率</div>
        </div>
    </div>

    <h2>失败测试详情</h2>
    <table>
        <thead>
            <tr>
                <th>测试名称</th>
                <th>类型</th>
                <th>错误信息</th>
                <th>可能原因</th>
                <th>修复建议</th>
            </tr>
        </thead>
        <tbody>
            {failure_rows if failure_rows else '<tr><td colspan="5" style="text-align:center;">所有测试通过！</td></tr>'}
        </tbody>
    </table>

    <div class="suggestions">
        <h3>修复建议</h3>
        <ul>
            {"".join(f"<li>{s}</li>" for s in analysis.get("suggestions", ["无建议"]))}
        </ul>
    </div>
</body>
</html>
        """
        return html

    def _generate_markdown_report(self, test_results: List[Dict], analysis: Dict, config: Dict) -> str:
        """生成 Markdown 报告"""
        passed = analysis.get("passed", 0)
        failed = analysis.get("failed", 0)
        skipped = analysis.get("skipped", 0)
        total = analysis.get("total", len(test_results))
        pass_rate = analysis.get("pass_rate", "0%")
        severity = analysis.get("severity", "unknown")

        md = f"""# CI/CD 自动化测试报告

## 概要信息

- **生成时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **严重程度**：{severity.upper()}
- **通过率**：{pass_rate}

## 测试统计

| 状态 | 数量 |
|------|------|
| 通过 | {passed} |
| 失败 | {failed} |
| 跳过 | {skipped} |
| 总计 | {total} |

## 失败详情

| 测试名称 | 类型 | 错误信息 | 可能原因 | 修复建议 |
|----------|------|----------|----------|----------|
"""

        for failure in analysis.get("failure_details", []):
            md += f"| {failure.get('test_name', '')} | {failure.get('test_type', '')} | {failure.get('error', '')} | {failure.get('likely_cause', '')} | {failure.get('fix_suggestion', '')} |\n"

        md += """
## 修复建议

"""
        for suggestion in analysis.get("suggestions", []):
            md += f"- {suggestion}\n"

        return md

    def _save_report(self, report: Any, format_type: str, config: Dict) -> str:
        """保存报告到文件"""
        output_dir = config.get("output_dir", "/tmp/test_reports")
        report_name = f"test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        import os
        os.makedirs(output_dir, exist_ok=True)

        if format_type == "json":
            report_path = f"{output_dir}/{report_name}.json"
            with open(report_path, 'w', encoding='utf-8') as f:
                if isinstance(report, dict):
                    json.dump(report, f, ensure_ascii=False, indent=2)
                else:
                    f.write(str(report))
        elif format_type == "html":
            report_path = f"{output_dir}/{report_name}.html"
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(report)
        elif format_type == "markdown":
            report_path = f"{output_dir}/{report_name}.md"
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(report)
        else:
            report_path = f"{output_dir}/{report_name}.txt"
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(str(report))

        return report_path
