"""
数据库初始化脚本

运行方式:
    python init_db.py              # 初始化数据库
    python init_db.py --reset     # 清除所有数据并重新初始化

确保 MySQL 已启动并创建了数据库:
    docker run -d --name mini_kb_mysql \
      -p 3306:3306 \
      -e MYSQL_ROOT_PASSWORD=password \
      -e MYSQL_DATABASE=mini_kb \
      mysql:8.0
"""
import pymysql
from sqlalchemy import create_engine, text

from config import settings


def create_database():
    """创建数据库（如果不存在）"""
    print(f"检查数据库: {settings.DB_NAME}")

    # 连接 MySQL 服务器（不带数据库名）
    connection = pymysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{settings.DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print(f"数据库 '{settings.DB_NAME}' 已创建或已存在")
    finally:
        connection.close()


def reset_database():
    """清除所有数据并重新创建表"""
    print("清除所有数据...")

    # 连接数据库
    connection = pymysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        database=settings.DB_NAME,
    )

    try:
        with connection.cursor() as cursor:
            # 禁用外键检查
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")

            # 获取所有表
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()

            # 删除所有表
            for (table_name,) in tables:
                print(f"  删除表: {table_name}")
                cursor.execute(f"DROP TABLE IF EXISTS `{table_name}`")

            # 启用外键检查
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")

        connection.commit()
        print("所有数据已清除!")
    finally:
        connection.close()


def create_tables():
    """创建所有表"""
    print("创建数据表...")

    from app import Base, engine

    # 导入所有模型以注册到 Base.metadata
    from app.models import (
        Tenant, User,
        KnowledgeBase, Document, Paragraph,
        ChatSession, ChatMessage
    )

    Base.metadata.create_all(bind=engine)
    print("数据表创建完成!")


def main():
    import sys

    print(f"数据库操作开始...")
    print(f"数据库地址: {settings.DB_HOST}:{settings.DB_PORT}")
    print(f"数据库名称: {settings.DB_NAME}")

    try:
        create_database()

        # 检查是否需要重置
        if len(sys.argv) > 1 and sys.argv[1] == '--reset':
            reset_database()

        create_tables()
        print("数据库初始化完成!")
    except Exception as e:
        print(f"数据库操作失败: {e}")
        raise


if __name__ == "__main__":
    main()
