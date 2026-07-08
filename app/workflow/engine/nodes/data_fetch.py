"""
数据采集节点

从 API/DB/文件 获取数据
"""
from typing import Dict, List, Optional, Any
import json
import csv
import io
from app.workflow.engine.nodes import INode, NodeResult


class DataFetchNode(INode):
    """数据采集节点"""

    type = "data-fetch"

    def execute(self, **kwargs) -> NodeResult:
        """执行数据采集"""
        fetch_config = self.node_params.get("fetch_config", {})
        source_type = fetch_config.get("source_type", "api")  # api | db | file
        source_config = fetch_config.get("source_config", {})
        output_field = fetch_config.get("output_field", "fetched_data")

        try:
            if source_type == "api":
                result = self._fetch_from_api(source_config)
            elif source_type == "db":
                result = self._fetch_from_db(source_config)
            elif source_type == "file":
                result = self._fetch_from_file(source_config)
            elif source_type == "context":
                result = self._fetch_from_context(source_config)
            else:
                return NodeResult(
                    node_variable={"fetch_error": f"不支持的数据源类型: {source_type}"},
                    global_variable={},
                    answer=None
                )

            return NodeResult(
                node_variable={
                    output_field: result,
                    f"{output_field}_count": len(result) if isinstance(result, list) else 1,
                    "fetch_status": "success"
                },
                global_variable={output_field: result},
                answer=None
            )

        except Exception as e:
            import traceback
            return NodeResult(
                node_variable={
                    "fetch_error": str(e),
                    "fetch_status": "failed",
                    "fetch_trace": traceback.format_exc()
                },
                global_variable={},
                answer=None
            )

    def _fetch_from_api(self, config: Dict) -> Any:
        """从 API 获取数据"""
        import requests

        url = config.get("url", "")
        method = config.get("method", "GET").upper()
        headers = config.get("headers", {})
        params = config.get("params", {})
        body = config.get("body", {})
        timeout = config.get("timeout", 30)

        if not url:
            raise ValueError("API URL 不能为空")

        if method == "GET":
            response = requests.get(url, headers=headers, params=params, timeout=timeout)
        elif method == "POST":
            response = requests.post(url, headers=headers, json=body, timeout=timeout)
        else:
            raise ValueError(f"不支持的 HTTP 方法: {method}")

        response.raise_for_status()

        # 解析响应
        content_type = response.headers.get("Content-Type", "")
        if "json" in content_type:
            return response.json()
        else:
            return {"raw": response.text}

    def _fetch_from_db(self, config: Dict) -> List[Dict]:
        """从数据库获取数据"""
        from app.services import get_db

        sql = config.get("sql", "")
        if not sql:
            raise ValueError("SQL 查询语句不能为空")

        db = next(get_db())
        try:
            result = db.execute(sql).fetchall()
            # 转换为字典列表
            columns = result[0].keys() if result else []
            return [dict(zip(columns, row)) for row in result]
        finally:
            db.close()

    def _fetch_from_file(self, config: Dict) -> List[Dict]:
        """从文件获取数据"""
        file_path = config.get("file_path", "")
        file_type = config.get("file_type", "json")  # json | csv | txt
        encoding = config.get("encoding", "utf-8")

        if not file_path:
            raise ValueError("文件路径不能为空")

        if file_type == "json":
            with open(file_path, 'r', encoding=encoding) as f:
                data = json.load(f)
                return data if isinstance(data, list) else [data]

        elif file_type == "csv":
            with open(file_path, 'r', encoding=encoding, newline='') as f:
                reader = csv.DictReader(f)
                return list(reader)

        elif file_type == "txt":
            with open(file_path, 'r', encoding=encoding) as f:
                lines = f.readlines()
                return [{"line": i + 1, "content": line.strip()} for i, line in enumerate(lines) if line.strip()]

        else:
            raise ValueError(f"不支持的文件类型: {file_type}")

    def _fetch_from_context(self, config: Dict) -> Any:
        """从上下文获取数据"""
        source_key = config.get("source_key", "")
        if not source_key:
            raise ValueError("上下文数据键不能为空")

        value = self.context.get(source_key)
        if value is None:
            raise ValueError(f"上下文中的 {source_key} 不存在")

        return value
