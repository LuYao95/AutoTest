#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
将futures_order.py中的SYMBOL_CONFIG移至src/config/symbol_price_config.py

此脚本执行以下操作：
1. 确保src/config/symbol_price_config.py文件已创建并包含SYMBOL_CONFIG
2. 修改futures_order.py，将SYMBOL_CONFIG的导入改为从src.config导入
3. 修改其他依赖SYMBOL_CONFIG的文件，更新导入路径
"""

import os
import re
import sys
import logging
from typing import List, Dict, Any

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("move_symbol_config")

def modify_futures_order_py():
    """修改futures_order.py文件，将SYMBOL_CONFIG的导入改为从src.config导入"""
    file_path = "futures_order.py"
    
    if not os.path.exists(file_path):
        logger.error(f"文件不存在: {file_path}")
        return False
    
    # 读取文件内容
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 创建备份
    backup_path = f"{file_path}.bak_config"
    with open(backup_path, 'w', encoding='utf-8') as f:
        f.write(content)
    logger.info(f"已创建备份: {backup_path}")
    
    # 替换SYMBOL_CONFIG的定义
    symbol_config_pattern = r'# 标的与价格步长和价格偏移量的映射\nSYMBOL_CONFIG = \{[^}]*\}'
    
    # 检查是否存在SYMBOL_CONFIG的定义
    if re.search(symbol_config_pattern, content, re.DOTALL):
        # 替换为从src.config导入
        new_content = re.sub(
            symbol_config_pattern,
            '# 从src.config导入价格步长配置\nfrom src.config import SYMBOL_CONFIG, get_symbol_config',
            content,
            flags=re.DOTALL
        )
        
        # 替换内部对SYMBOL_CONFIG的自引用
        new_content = re.sub(
            r'from src.config import SYMBOL_CONFIG',
            '# 使用已导入的SYMBOL_CONFIG',
            new_content
        )
        
        # 写回文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        logger.info(f"已修改 {file_path}: SYMBOL_CONFIG的定义替换为从src.config导入")
        return True
    else:
        logger.warning(f"在 {file_path} 中未找到SYMBOL_CONFIG的定义")
        return False

def update_imports_in_file(file_path: str) -> bool:
    """更新文件中的导入语句"""
    if not os.path.exists(file_path):
        logger.error(f"文件不存在: {file_path}")
        return False
    
    # 读取文件内容
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 创建备份
    backup_path = f"{file_path}.bak_import"
    with open(backup_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    # 替换导入语句
    modified = False
    
    # 替换 from src.config import SYMBOL_CONFIG
    if re.search(r'from src.config import SYMBOL_CONFIG', content):
        content = re.sub(
            r'from src.config import SYMBOL_CONFIG',
            'from src.config import SYMBOL_CONFIG',
            content
        )
        modified = True
    
    # 替换 from futures_order import FuturesOrder
from src.config import SYMBOL_CONFIG
    if re.search(r'from futures_order import FuturesOrder
from src.config import SYMBOL_CONFIG', content):
        content = re.sub(
            r'from futures_order import FuturesOrder
from src.config import SYMBOL_CONFIG',
            'from futures_order import FuturesOrder\nfrom src.config import SYMBOL_CONFIG',
            content
        )
        modified = True
    
    if modified:
        # 写回文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        logger.info(f"已更新 {file_path} 中的导入语句")
        return True
    else:
        logger.info(f"文件 {file_path} 不需要更新导入语句")
        return False

def find_files_with_symbol_config() -> List[str]:
    """查找使用了SYMBOL_CONFIG的文件"""
    files = []
    
    # 使用grep命令查找
    try:
        import subprocess
        result = subprocess.run(
            ['grep', '-l', 'SYMBOL_CONFIG', '--include="*.py"', '-r', '.'],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            files = [f.strip() for f in result.stdout.split('\n') if f.strip()]
    except Exception as e:
        logger.warning(f"使用grep查找文件失败: {e}")
    
    # 如果grep失败或找不到文件，使用手动列表
    if not files:
        files = [
            "futures_order.py",
            "futures_trading_advanced.py",
            "test_price_calculation.py",
            "test_new_price_calculation.py",
            "fix_si2512_price_step.py",
            "fix_all_price_steps.py",
            "fix_zm2512_price_step.py",
            "fix_remaining_price_steps.py",
            "fix_nq2512_price_step.py"
        ]
    
    # 排除src/config目录下的文件
    files = [f for f in files if not f.startswith("src/config/")]
    
    return files

def main():
    """主函数"""
    logger.info("开始将SYMBOL_CONFIG移至src/config/symbol_price_config.py")
    
    # 确保src/config目录存在
    os.makedirs("src/config", exist_ok=True)
    
    # 确保symbol_price_config.py已创建
    if not os.path.exists("src/config/symbol_price_config.py"):
        logger.error("src/config/symbol_price_config.py文件不存在，请先创建")
        return False
    
    # 修改futures_order.py
    if not modify_futures_order_py():
        logger.error("修改futures_order.py失败")
        return False
    
    # 查找并更新其他文件的导入语句
    files = find_files_with_symbol_config()
    logger.info(f"找到 {len(files)} 个使用了SYMBOL_CONFIG的文件")
    
    success_count = 0
    for file_path in files:
        if file_path != "futures_order.py" and os.path.exists(file_path):
            if update_imports_in_file(file_path):
                success_count += 1
    
    logger.info(f"成功更新了 {success_count}/{len(files)-1} 个文件的导入语句")
    
    logger.info("SYMBOL_CONFIG移至src/config/symbol_price_config.py的操作完成")
    logger.info("请运行测试以确保所有功能正常")
    
    return True

if __name__ == "__main__":
    sys.exit(0 if main() else 1)
