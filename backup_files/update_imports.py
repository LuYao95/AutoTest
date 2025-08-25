"""
更新导入语句以符合重构标准

此脚本用于更新代码中的导入语句，使其符合重构后的代码结构标准。
主要修改：
1. 将 from futures_order import FuturesOrder 修改为 from src.api.order import FuturesOrder, SYMBOL_CONFIG
2. 更新相关文件中对 futures_order 的引用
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
        
        # 替换 from futures_order import FuturesOrder
        updated_content = re.sub(
            r'from futures_order import FuturesOrder',
            'from src.api.order import FuturesOrder, SYMBOL_CONFIG',
            updated_content
        )
        
        # 替换 from src.config import SYMBOL_CONFIG
        updated_content = re.sub(
            r'from src.config import SYMBOL_CONFIG',
            'from src.api.order import SYMBOL_CONFIG',
            updated_content
        )
        
        # 替换 from futures_order import FuturesOrder
from src.config import SYMBOL_CONFIG
        updated_content = re.sub(
            r'from futures_order import FuturesOrder
from src.config import SYMBOL_CONFIG',
            'from src.api.order import FuturesOrder, SYMBOL_CONFIG',
            updated_content
        )
        
        # 替换 from futures_order import FuturesOrder, SYMBOL_PRICE_OFFSETS
        updated_content = re.sub(
            r'from futures_order import FuturesOrder, SYMBOL_PRICE_OFFSETS',
            'from src.api.order import FuturesOrder, SYMBOL_CONFIG',
            updated_content
        )
        
        # 替换 from futures_order import SYMBOL_PRICE_OFFSETS
        updated_content = re.sub(
            r'from futures_order import SYMBOL_PRICE_OFFSETS',
            'from src.api.order import SYMBOL_CONFIG',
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
    
    updated_files = []
    
    # 更新指定文件
    for file_path in files_to_update:
        if os.path.exists(file_path):
            if update_imports_in_file(file_path):
                updated_files.append(file_path)
        else:
            print(f"文件不存在: {file_path}")
    
    # 输出更新结果
    if updated_files:
        print(f"\n成功更新了 {len(updated_files)} 个文件:")
        for file in updated_files:
            print(f"- {file}")
    else:
        print("\n没有文件需要更新。")

if __name__ == "__main__":
    main()
