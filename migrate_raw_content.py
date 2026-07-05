"""
数据库迁移脚本 - 添加 raw_content 字段

运行方式:
    python migrate_raw_content.py
"""
import pymysql
from config import settings


def migrate():
    """添加 raw_content 字段到 documents 表"""
    print(f"连接数据库: {settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}")

    connection = pymysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        database=settings.DB_NAME,
    )

    try:
        with connection.cursor() as cursor:
            # 检查字段是否已存在
            cursor.execute("DESCRIBE documents")
            columns = [row[0] for row in cursor.fetchall()]

            if 'raw_content' in columns:
                print("字段 'raw_content' 已存在，跳过迁移")
                return

            # 添加 raw_content 字段
            sql = """
            ALTER TABLE documents
            ADD COLUMN raw_content LONGBLOB NULL
            COMMENT 'PDF 等二进制原始内容'
            AFTER content
            """
            cursor.execute(sql)
            connection.commit()
            print("字段 'raw_content' 添加成功!")

    finally:
        connection.close()


if __name__ == "__main__":
    migrate()