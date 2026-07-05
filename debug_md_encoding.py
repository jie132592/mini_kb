"""
检查 md 文件编码
"""
import sys
import os

def check_file_encoding(file_path):
    """检查文件编码"""
    print(f"=== 检查文件: {file_path} ===\n")

    # 读取文件内容（尝试不同编码）
    encodings = ['utf-8', 'gbk', 'gb2312', 'gb18030', 'latin-1']

    for encoding in encodings:
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                content = f.read()
            print(f"成功使用编码: {encoding}")
            print(f"文件大小: {os.path.getsize(file_path)} bytes")
            print(f"\n前500字符预览:")
            print(content[:500])
            return encoding, content
        except UnicodeDecodeError as e:
            print(f"{encoding} 失败: {e}")
            continue

    # 尝试二进制读取
    print("\n尝试二进制读取...")
    with open(file_path, 'rb') as f:
        raw_bytes = f.read()
    print(f"原始字节前100: {raw_bytes[:100]}")

    return None, None

if __name__ == "__main__":
    # 检查桌面
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    print(f"桌面路径: {desktop}\n")

    # 列出桌面上的 md 文件
    md_files = [f for f in os.listdir(desktop) if f.endswith('.md')]
    print(f"桌面上的 md 文件: {md_files}\n")

    if len(sys.argv) > 1:
        file_path = sys.argv[1]
        check_file_encoding(file_path)
    elif md_files:
        # 检查最新的 md 文件
        md_files_with_time = [(f, os.path.getmtime(os.path.join(desktop, f))) for f in md_files]
        md_files_with_time.sort(key=lambda x: x[1], reverse=True)
        latest = md_files_with_time[0][0]
        file_path = os.path.join(desktop, latest)
        check_file_encoding(file_path)
    else:
        print("请提供文件路径: python debug_md_encoding.py <文件路径>")