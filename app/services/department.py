"""
部门服务
"""
from typing import Optional, List, Tuple
from sqlalchemy.orm import Session

from app.models import Department, User, KnowledgeBase


class DepartmentService:
    """部门服务"""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        tenant_id: int,
        name: str,
        code: str,
        parent_id: int = None,
        description: str = ""
    ) -> Department:
        """创建部门"""
        dept = Department(
            tenant_id=tenant_id,
            name=name,
            code=code,
            parent_id=parent_id,
            description=description
        )
        self.db.add(dept)
        self.db.commit()
        self.db.refresh(dept)
        return dept

    def get(self, dept_id: int, tenant_id: int) -> Optional[Department]:
        """获取部门详情"""
        return self.db.query(Department).filter(
            Department.id == dept_id,
            Department.tenant_id == tenant_id
        ).first()

    def list(
        self,
        tenant_id: int,
        page: int = 1,
        page_size: int = 100,
        keyword: str = None
    ) -> Tuple[List[Department], int]:
        """获取部门列表"""
        query = self.db.query(Department).filter(
            Department.tenant_id == tenant_id
        )

        if keyword:
            query = query.filter(Department.name.like(f"%{keyword}%"))

        total = query.count()
        depts = query.order_by(Department.created_at.desc())\
            .offset((page - 1) * page_size)\
            .limit(page_size)\
            .all()
        return depts, total

    def list_all(self, tenant_id: int) -> List[Department]:
        """获取所有部门（树形结构用）"""
        return self.db.query(Department).filter(
            Department.tenant_id == tenant_id
        ).order_by(Department.created_at).all()

    def update(
        self,
        dept_id: int,
        tenant_id: int,
        name: str = None,
        code: str = None,
        parent_id: int = None,
        leader_user_id: int = None,
        description: str = None
    ) -> Optional[Department]:
        """更新部门"""
        dept = self.get(dept_id, tenant_id)
        if not dept:
            return None

        if name is not None:
            dept.name = name
        if code is not None:
            dept.code = code
        if parent_id is not None:
            dept.parent_id = parent_id
        if leader_user_id is not None:
            dept.leader_user_id = leader_user_id
        if description is not None:
            dept.description = description

        self.db.commit()
        self.db.refresh(dept)
        return dept

    def delete(self, dept_id: int, tenant_id: int) -> bool:
        """
        删除部门
        注意: 不会级联删除子部门，需要先删除子部门
        删除后会:
        - 将该部门下用户的 department_id 设为 NULL
        - 将该部门负责人的 leader_user_id 设为 NULL
        """
        dept = self.get(dept_id, tenant_id)
        if not dept:
            return False

        # 检查是否有子部门
        children = self.db.query(Department).filter(
            Department.parent_id == dept_id,
            Department.tenant_id == tenant_id
        ).count()
        if children > 0:
            raise ValueError("请先删除子部门")

        # 将该部门下用户的 department_id 设为 NULL
        self.db.query(User).filter(
            User.department_id == dept_id
        ).update({"department_id": None})

        # 将引用该部门的知识库的 department_id 设为 NULL
        self.db.query(KnowledgeBase).filter(
            KnowledgeBase.department_id == dept_id
        ).update({"department_id": None})

        # 删除部门
        self.db.delete(dept)
        self.db.commit()
        return True

    def get_user_count(self, dept_id: int) -> int:
        """获取部门用户数"""
        return self.db.query(User).filter(
            User.department_id == dept_id
        ).count()

    def get_leader_username(self, leader_user_id: int) -> str:
        """获取部门负责人用户名"""
        if not leader_user_id:
            return ""
        user = self.db.query(User).filter(User.id == leader_user_id).first()
        return user.username if user else ""

    def build_tree(self, tenant_id: int) -> List[dict]:
        """构建部门树"""
        depts = self.list_all(tenant_id)

        # 转换为 dict
        dept_dict = {}
        for dept in depts:
            dept_dict[dept.id] = {
                "id": dept.id,
                "name": dept.name,
                "code": dept.code,
                "parent_id": dept.parent_id,
                "description": dept.description or "",
                "user_count": self.get_user_count(dept.id),
                "children": []
            }
        """
        dept_dict = {
            1: {"id":1, "name":"总公司", "children":[]},
            2: {"id":2, "name":"研发部", "parent_id":1, "children":[]},
            3: {"id":3, "name":"前端组", "parent_id":2, "children":[]},
        }
        """
        # 构建树
        roots = []
        for dept in depts:
            # 判断有父id且父id在字典里
            if dept.parent_id and dept.parent_id in dept_dict:
                # 找到父部门，把当前部门塞进父部门里
                dept_dict[dept.parent_id]["children"].append(dept_dict[dept.id])
            else:
                # parent_id 为 None / 父部门不存在 = 根部门（一级部门）
                roots.append(dept_dict[dept.id])

        return roots
