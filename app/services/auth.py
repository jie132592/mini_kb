"""
认证服务
"""
from typing import Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models import User, Tenant, UserRole
from app.core.security import verify_password, get_password_hash, create_token_for_user


class AuthService:
    """认证服务"""

    def __init__(self, db: Session):
        self.db = db

    def register(
        self,
        tenant_name: str,
        tenant_code: str,
        username: str,
        email: str,
        password: str
    ) -> Tuple[Optional[User], Optional[str]]:
        """
        注册新用户（同时创建租户）

        Args:
            tenant_name: 租户名称
            tenant_code: 租户编码（唯一）
            username: 用户名
            email: 邮箱
            password: 密码

        Returns:
            (User, None) 表示成功
            (None, error_message) 表示失败
        """
        # 检查租户编码是否已存在
        existing_tenant = self.db.query(Tenant).filter(Tenant.code == tenant_code).first()
        if existing_tenant:
            return None, "租户编码已存在"

        # 检查租户名称是否已存在
        existing_tenant_name = self.db.query(Tenant).filter(Tenant.name == tenant_name).first()
        if existing_tenant_name:
            return None, "租户名称已存在"

        # 创建租户
        tenant = Tenant(
            name=tenant_name,
            code=tenant_code,
            status=1
        )
        self.db.add(tenant)
        self.db.flush()

        # 创建用户（第一个用户设为租户管理员）
        user = User(
            tenant_id=tenant.id,
            username=username,
            email=email,
            password=get_password_hash(password),
            role=UserRole.TENANT_ADMIN,
            is_active=1,
            is_tenant_admin=1
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        return user, None

    def login(
        self,
        tenant_code: str,
        username: str,
        password: str
    ) -> Tuple[Optional[dict], Optional[str]]:
        """
        用户登录

        Args:
            tenant_code: 租户编码
            username: 用户名
            password: 密码

        Returns:
            (token_info, None) 表示成功
            (None, error_message) 表示失败
        """
        # 查找租户
        tenant = self.db.query(Tenant).filter(Tenant.code == tenant_code).first()
        if not tenant:
            return None, "租户不存在"

        if tenant.status != 1:
            return None, "租户已被禁用"

        # 查找用户
        user = self.db.query(User).filter(
            User.tenant_id == tenant.id,
            User.username == username
        ).first()

        if not user:
            return None, "用户不存在"

        if user.is_active != 1:
            return None, "用户已被禁用"

        # 验证密码
        if not verify_password(password, user.password):
            return None, "密码错误"

        # 更新最后登录时间
        from datetime import datetime
        user.last_login_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.db.commit()

        # 生成 Token
        token_info = create_token_for_user(
            user_id=user.id,
            tenant_id=tenant.id,
            username=user.username
        )

        return token_info, None

    def get_user_by_id(self, user_id: int, tenant_id: int) -> Optional[User]:
        """根据ID获取用户"""
        return self.db.query(User).filter(
            User.id == user_id,
            User.tenant_id == tenant_id
        ).first()

    def change_password(
        self,
        user_id: int,
        tenant_id: int,
        old_password: str,
        new_password: str
    ) -> Tuple[bool, Optional[str]]:
        """
        修改密码

        Returns:
            (True, None) 表示成功
            (False, error_message) 表示失败
        """
        user = self.get_user_by_id(user_id, tenant_id)
        if not user:
            return False, "用户不存在"

        if not verify_password(old_password, user.password):
            return False, "旧密码错误"

        user.password = get_password_hash(new_password)
        self.db.commit()

        return True, None
