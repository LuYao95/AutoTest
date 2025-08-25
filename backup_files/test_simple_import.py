"""
简单测试导入
"""

import sys
print(f"Python路径: {sys.path}")

# 添加当前目录到路径
if '.' not in sys.path:
    sys.path.append('.')
    print("已添加当前目录到Python路径")

print(f"更新后的Python路径: {sys.path}")

try:
    from src.api.order import FuturesOrder, SYMBOL_CONFIG
    print(f"成功导入 FuturesOrder 和 SYMBOL_CONFIG")
    print(f"SYMBOL_CONFIG 包含 {len(SYMBOL_CONFIG)} 个标的配置")
except Exception as e:
    print(f"导入失败: {e}")
    
    # 尝试直接导入
    try:
        import src.api.order
        print("成功导入 src.api.order 模块")
    except ImportError as ie:
        print(f"无法导入 src.api.order 模块: {ie}")
    
    # 检查文件是否存在
    import os
    file_path = os.path.join('src', 'api', 'order.py')
    if os.path.exists(file_path):
        print(f"文件存在: {file_path}")
    else:
        print(f"文件不存在: {file_path}")
    
    # 检查__init__.py文件
    init_path = os.path.join('src', 'api', '__init__.py')
    if os.path.exists(init_path):
        print(f"__init__.py 文件存在")
        with open(init_path, 'r', encoding='utf-8') as f:
            content = f.read()
            print(f"__init__.py 内容: {content}")
    else:
        print(f"__init__.py 文件不存在")
