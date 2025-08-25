#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
更新项目中所有文件的导入语句，确保从正确的位置导入SYMBOL_CONFIG
"""

import os
import re
import sys
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("update_imports")

def update_file_imports(file_path):
    """更新文件中的导入语句"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 创建备份
        backup_path = f"{file_path}.bak_import_update"
        with open(backup_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # 替换 from futures_order import SYMBOL_CONFIG
        pattern1 = r'from futures_order import SYMBOL_CONFIG'
        if re.search(pattern1, content):
            content = re.sub(pattern1, 'from src.config import SYMBOL_CONFIG', content)
            logger.info(f"更新了 {file_path} 中的导入语句: {pattern1}")
        
        # 替换 from futures_order import FuturesOrder, SYMBOL_CONFIG
        pattern2 = r'from futures_order import FuturesOrder, SYMBOL_CONFIG'
        if re.search(pattern2, content):
            content = re.sub(pattern2, 'from futures_order import FuturesOrder\nfrom src.config import SYMBOL_CONFIG', content)
            logger.info(f"更新了 {file_path} 中的导入语句: {pattern2}")
        
        # 写回文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return True
    except Exception as e:
        logger.error(f"更新文件 {file_path} 时发生错误: {e}")
        return False

def find_files_with_incorrect_imports():
    """查找导入语句不正确的文件"""
    incorrect_files = []
    
    # 主要文件列表
    main_files = [
        "create_adapter_for_futures_order.py",
        "fix_zc2512_price.py",
        "fix_zc2512_price_step.py",
        "test_futures_order_adapter.py",
        "update_imports.py",
        "fix_futures_order.py",
        "fix_imports_short_term.py",
        "move_symbol_config.py"
    ]
    
    for file_path in main_files:
        if os.path.exists(file_path):
            incorrect_files.append(file_path)
    
    return incorrect_files

def main():
    """主函数"""
    # 查找导入语句不正确的文件
    incorrect_files = find_files_with_incorrect_imports()
    logger.info(f"找到 {len(incorrect_files)} 个文件需要更新导入语句")
    
    # 更新导入语句
    success_count = 0
    for file_path in incorrect_files:
        logger.info(f"更新文件: {file_path}")
        if update_file_imports(file_path):
            success_count += 1
    
    logger.info(f"成功更新了 {success_count}/{len(incorrect_files)} 个文件的导入语句")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
