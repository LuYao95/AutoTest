"""
短期解决方案：修复导入问题

此脚本用于实现短期解决方案，修复导入问题。
主要修改：
1. 恢复所有文件中的导入语句，使用原始的 from futures_order import FuturesOrder
from src.config import SYMBOL_CONFIG
"""

import os
import re
import sys

def restore_imports_in_file(file_path):
    """
    恢复指定文件中的导入语句
    """
    try:
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 替换导入语句
        updated_content = content
        
        # 替换 from src.api.order import FuturesOrder, SYMBOL_CONFIG
        updated_content = re.sub(
            r'from src\.api\.order import FuturesOrder, SYMBOL_CONFIG',
            'from futures_order import FuturesOrder
from src.config import SYMBOL_CONFIG',
            updated_content
        )
        
        # 替换 from src.api.order import SYMBOL_CONFIG
        updated_content = re.sub(
            r'from src\.api\.order import SYMBOL_CONFIG',
            'from src.config import SYMBOL_CONFIG',
            updated_content
        )
        
        # 如果内容有变化，写回文件
        if content != updated_content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(updated_content)
            print(f"已恢复文件: {file_path}")
            return True
        else:
            print(f"文件无需恢复: {file_path}")
            return False
    
    except Exception as e:
        print(f"恢复文件 {file_path} 时出错: {e}")
        return False

def restore_imports_in_directory(directory):
    """
    恢复指定目录下所有Python文件中的导入语句
    """
    restored_files = []
    
    for root, _, files in os.walk(directory):
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                if restore_imports_in_file(file_path):
                    restored_files.append(file_path)
    
    return restored_files

def main():
    """
    主函数
    """
    # 要恢复的文件列表
    files_to_restore = [
        'futures_trading_advanced.py',
        'test_new_price_calculation.py',
        'test_price_calculation.py',
        'fix_si2512_price_step.py',
        'fix_nq2512_price_step.py',
        'fix_remaining_price_steps.py',
        'fix_zm2512_price_step.py',
        'fix_all_price_steps.py',
        'fix_zc2512_price_step.py',
        'fix_zc2512_price.py'
    ]
    
    restored_files = []
    
    # 恢复指定文件
    for file_path in files_to_restore:
        if os.path.exists(file_path):
            if restore_imports_in_file(file_path):
                restored_files.append(file_path)
        else:
            print(f"文件不存在: {file_path}")
    
    # 输出恢复结果
    if restored_files:
        print(f"\n成功恢复了 {len(restored_files)} 个文件:")
        for file in restored_files:
            print(f"- {file}")
    else:
        print("\n没有文件需要恢复。")

if __name__ == "__main__":
    main()
