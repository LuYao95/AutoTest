"""
测试重构后的导入是否正确
"""

import os
import sys
import json
import logging
import requests
from datetime import datetime

# 添加当前目录到Python路径
sys.path.append('.')

# 导入日志模块
from src.utils.direct_logger import get_module_logger, init_log_directories

# 初始化日志目录
init_log_directories()

# 获取日志记录器
logger = get_module_logger("test_fixed_imports")

def test_imports():
    """
    测试导入是否正确
    """
    try:
        # 尝试导入重构后的模块
        from src.api.order import FuturesOrder, SYMBOL_CONFIG
        
        # 打印导入的模块信息
        logger.info("成功导入 FuturesOrder 和 SYMBOL_CONFIG")
        logger.info(f"SYMBOL_CONFIG 包含 {len(SYMBOL_CONFIG)} 个标的配置")
        
        # 打印SI2512的配置
        si2512_config = SYMBOL_CONFIG.get("SI2512", {})
        logger.info(f"SI2512 配置: step={si2512_config.get('step')}, offset={si2512_config.get('offset')}")
        
        # 创建FuturesOrder实例
        order = FuturesOrder()
        logger.info(f"成功创建 FuturesOrder 实例")
        
        return True
    except Exception as e:
        logger.error(f"导入测试失败: {e}")
        return False

if __name__ == "__main__":
    if test_imports():
        print("导入测试成功！")
    else:
        print("导入测试失败！")
        sys.exit(1)
