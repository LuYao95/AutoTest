#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
检查项目中的导入语句，确保所有文件都从正确的位置导入SYMBOL_CONFIG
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
logger = logging.getLogger("check_imports")

def check_file_imports(file_path):
    """检查文件中的导入语句"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查是否从futures_order导入SYMBOL_CONFIG
        old_import_pattern = r'from futures_order import .*SYMBOL_CONFIG'
        old_imports = re.findall(old_import_pattern, content)
        
        # 检查是否从src.config导入SYMBOL_CONFIG
        new_import_pattern = r'from src\.config import .*SYMBOL_CONFIG'
        new_imports = re.findall(new_import_pattern, content)
        
        if old_imports:
            logger.warning(f"文件 {file_path} 仍然从futures_order导入SYMBOL_CONFIG: {old_imports}")
            return False
        elif new_imports:
            logger.info(f"文件 {file_path} 正确从src.config导入SYMBOL_CONFIG")
            return True
        else:
            # 如果文件不导入SYMBOL_CONFIG，则不需要修改
            return True
    except Exception as e:
        logger.error(f"检查文件 {file_path} 时发生错误: {e}")
        return False

def find_python_files(directory="."):
    """查找目录中的Python文件"""
    python_files = []
    for root, dirs, files in os.walk(directory):
        # 跳过.git目录和__pycache__目录
        if '.git' in dirs:
            dirs.remove('.git')
        if '__pycache__' in dirs:
            dirs.remove('__pycache__')
        
        for file in files:
            if file.endswith('.py'):
                python_files.append(os.path.join(root, file))
    
    return python_files

def update_file_imports(file_path):
    """更新文件中的导入语句"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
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

def main():
    """主函数"""
    # 查找Python文件
    python_files = find_python_files()
    logger.info(f"找到 {len(python_files)} 个Python文件")
    
    # 检查导入语句
    incorrect_files = []
    for file_path in python_files:
        # 跳过src/config目录下的文件和备份文件
        if file_path.startswith('src/config/') or '.bak' in file_path:
            continue
        
        # 跳过当前脚本
        if os.path.basename(file_path) == os.path.basename(__file__):
            continue
        
        if not check_file_imports(file_path):
            incorrect_files.append(file_path)
    
    # 输出结果
    if incorrect_files:
        logger.warning(f"发现 {len(incorrect_files)} 个文件的导入语句需要更新")
        for file_path in incorrect_files:
            logger.info(f"更新文件: {file_path}")
            update_file_imports(file_path)
    else:
        logger.info("所有文件的导入语句都是正确的")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
