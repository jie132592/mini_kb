"""
数据分发节点

推送到下游系统
"""
from typing import Dict, Any
import json
import csv
import io
from app.workflow.engine.nodes import INode, NodeResult


class DataDeliverNode(INode):
    """数据分发节点"""

    type = "data-deliver"

    def execute(self, **kwargs) -> NodeResult:
        """执行数据分发"""
        deliver_config = self.node_params.get("deliver_config", {})
        input_field = deliver_config.get("input_field", "validated_data")
        target_type = deliver_config.get("target_type", "api")  # api | db | file | context

        # 获取输入数据
        data = self.context.get(input_field)
        if data is None:
            return NodeResult(
                node_variable={"deliver_error": f"输入字段 {input_field} 不存在"},
                global_variable={},
                answer=None
            )

        # 确保是列表
        if not isinstance(data, list):
            data = [data]

        try:
            if target_type == "api":
                result = self._deliver_to_api(data, deliver_config.get("api_config", {}))
            elif target_type == "db":
                result = self._deliver_to_db(data, deliver_config.get("db_config", {}))
            elif target_type == "file":
                result = self._deliver_to_file(data, deliver_config.get("file_config", {}))
            elif target_type == "context":
                result = self._deliver_to_context(data, deliver_config.get("context_config", {}))
            else:
                return NodeResult(
                    node_variable={"deliver_error": f"不支持的分发目标: {target_type}"},
                    global_variable={},
                    answer=None
                )

            return NodeResult(
                node_variable={
                    "deliver_status": "success",
                    "deliver_count": len(data),
                    "deliver_target": target_type,
                    "deliver_result": result
                },
                global_variable={},
                answer=f"成功分发 {len(data)} 条数据到 {target_type}"
            )

        except Exception as e:
            import traceback
            return NodeResult(
                node_variable={
                    "deliver_error": str(e),
                    "deliver_status": "failed",
                    "deliver_trace": traceback.format_exc()
                },
                global_variable={},
                answer=f"数据分发失败: {str(e)}"
            )

    def _deliver_to_api(self, data: list, config: Dict) -> Dict:
        """推送到 API"""
        import requests

        url = config.get("url", "")
        method = config.get("method", "POST").upper()
        headers = config.get("headers", {})
        batch_mode = config.get("batch_mode", "single")  # single=逐条, all=一次性
        timeout = config.get("timeout", 30)

        if not url:
            raise ValueError("API URL 不能为空")

        results = []
        if batch_mode == "single":
            for item in data:
                if method == "POST":
                    resp = requests.post(url, json=item, headers=headers, timeout=timeout)
                else:
                    resp = requests.put(url, json=item, headers=headers, timeout=timeout)
                resp.raise_for_status()
                results.append({"status": resp.status_code, "data": item})
        else:
            if method == "POST":
                resp = requests.post(url, json=data, headers=headers, timeout=timeout)
            else:
                resp = requests.put(url, json=data, headers=headers, timeout=timeout)
            resp.raise_for_status()
            results = [{"status": resp.status_code, "count": len(data)}]

        return {"delivered": len(results), "results": results}

    def _deliver_to_db(self, data: list, config: Dict) -> Dict:
        """写入数据库"""
        from app.services import get_db
        from sqlalchemy import insert

        table_name = config.get("table_name", "")
        if not table_name:
            raise ValueError("表名不能为空")

        db = next(get_db())
        try:
            # 动态获取表模型
            model_class = self._get_table_model(table_name)
            if not model_class:
                raise ValueError(f"表 {table_name} 不存在")

            # 批量插入
            db.execute(model_class.__table__.insert(), data)
            db.commit()

            return {"delivered": len(data), "table": table_name}
        finally:
            db.close()

    def _get_table_model(self, table_name: str):
        """获取表模型"""
        # 简单实现，实际项目中应该有更好的方式
        from app.models import User, Document, KnowledgeBase, Department

        table_map = {
            "users": User,
            "documents": Document,
            "knowledge_bases": KnowledgeBase,
            "departments": Department,
        }

        return table_map.get(table_name)

    def _deliver_to_file(self, data: list, config: Dict) -> Dict:
        """写入文件"""
        file_path = config.get("file_path", "")
        file_type = config.get("file_type", "json")  # json | csv
        encoding = config.get("encoding", "utf-8")
        mode = config.get("mode", "overwrite")  # overwrite | append

        if not file_path:
            raise ValueError("文件路径不能为空")

        if file_type == "json":
            mode_str = 'w' if mode == "overwrite" else 'a'
            with open(file_path, mode_str, encoding=encoding) as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

        elif file_type == "csv":
            if not data:
                return {"delivered": 0}

            mode_str = 'w' if mode == "overwrite" else 'a'
            with open(file_path, mode_str, encoding=encoding, newline='') as f:
                writer = csv.DictWriter(f, fieldnames=data[0].keys())
                if mode == "overwrite":
                    writer.writeheader()
                writer.writerows(data)

        else:
            raise ValueError(f"不支持的文件类型: {file_type}")

        return {"delivered": len(data), "file": file_path}

    def _deliver_to_context(self, data: list, config: Dict) -> Dict:
        """写入上下文"""
        target_key = config.get("target_key", "delivered_data")

        # 直接写入全局上下文
        self.workflow.context[target_key] = data

        return {"delivered": len(data), "key": target_key}
