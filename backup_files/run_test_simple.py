"""
期货交易性能测试入口脚本（简化版）
"""

import os
import sys
import logging

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)

def main():
    """主函数"""
    logger.info("=" * 50)
    logger.info("期货交易性能测试")
    logger.info("=" * 50)
    logger.info("模块化重构完成！")
    logger.info("请参考README.md了解如何使用重构后的代码。")
    logger.info("=" * 50)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())