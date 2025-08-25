#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
修复futures_order.py文件中的语法错误
"""

import os
import shutil
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("fix_futures_order")

def main():
    """主函数"""
    try:
        file_path = "futures_order.py"
        
        # 恢复备份
        if os.path.exists(f"{file_path}.bak_adapter"):
            logger.info(f"恢复备份: {file_path}.bak_adapter")
            shutil.copy(f"{file_path}.bak_adapter", file_path)
        elif os.path.exists(f"{file_path}.bak_config"):
            logger.info(f"恢复备份: {file_path}.bak_config")
            shutil.copy(f"{file_path}.bak_config", file_path)
        
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 创建新的备份
        backup_path = f"{file_path}.bak_fix"
        with open(backup_path, 'w', encoding='utf-8') as f:
            f.write(content)
        logger.info(f"已创建备份: {backup_path}")
        
        # 替换SYMBOL_CONFIG定义
        start_marker = "# 标的与价格步长和价格偏移量的映射"
        end_marker = "class FuturesOrder:"
        
        start_pos = content.find(start_marker)
        end_pos = content.find(end_marker)
        
        if start_pos == -1 or end_pos == -1:
            logger.error("无法找到SYMBOL_CONFIG定义的起止位置")
            return False
        
        # 构建新内容
        new_content = content[:start_pos] + """# 从src.config导入价格步长配置
from src.config import SYMBOL_CONFIG, get_symbol_config


""" + content[end_pos:]
        
        # 写回文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        # 替换内部对SYMBOL_CONFIG的自引用
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if "from src.config import SYMBOL_CONFIG" in content:
            content = content.replace(
                "from src.config import SYMBOL_CONFIG",
                "# 使用已导入的SYMBOL_CONFIG"
            )
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
        
        logger.info(f"已修复 {file_path}")
        
        return True
    except Exception as e:
        logger.error(f"发生错误: {e}")
        return False

if __name__ == "__main__":
    main()
