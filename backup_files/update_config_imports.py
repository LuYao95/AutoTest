"""
更新配置导入语句

此脚本用于更新代码中的配置导入语句，使用统一的配置管理模块。
"""

import os
import re
import sys

def update_imports_in_file(file_path):
    """
    更新指定文件中的导入语句
    """
    try:
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 替换导入语句
        updated_content = content
        
        # 替换 from futures_test_config import ... 为 from src.config import ...
        updated_content = re.sub(
            r'from futures_test_config import (.*)',
            r'from src.config import \1',
            updated_content
        )
        
        # 替换 from src.config.futures_test_config import ... 为 from src.config import ...
        updated_content = re.sub(
            r'from src\.config\.futures_test_config import (.*)',
            r'from src.config import \1',
            updated_content
        )
        
        # 如果内容有变化，写回文件
        if content != updated_content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(updated_content)
            print(f"已更新文件: {file_path}")
            return True
        else:
            print(f"文件无需更新: {file_path}")
            return False
    
    except Exception as e:
        print(f"更新文件 {file_path} 时出错: {e}")
        return False

def update_imports_in_directory(directory):
    """
    更新指定目录下所有Python文件中的导入语句
    """
    updated_files = []
    
    for root, _, files in os.walk(directory):
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                if update_imports_in_file(file_path):
                    updated_files.append(file_path)
    
    return updated_files

def main():
    """
    主函数
    """
    # 要更新的文件列表
    files_to_update = [
        'futures_trading_advanced.py',
        'run_simple.py',
        'run_advanced_test.py',
        'test_new_price_calculation.py',
        'test_price_calculation.py'
    ]
    
    updated_files = []
    
    # 更新指定文件
    for file_path in files_to_update:
        if os.path.exists(file_path):
            if update_imports_in_file(file_path):
                updated_files.append(file_path)
        else:
            print(f"文件不存在: {file_path}")
    
    # 更新src目录下的文件
    src_updated_files = update_imports_in_directory('src')
    updated_files.extend(src_updated_files)
    
    # 输出更新结果
    if updated_files:
        print(f"\n成功更新了 {len(updated_files)} 个文件:")
        for file in updated_files:
            print(f"- {file}")
    else:
        print("\n没有文件需要更新。")

if __name__ == "__main__":
    main()
