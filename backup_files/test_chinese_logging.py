"""
测试中文日志显示是否正常
"""

import os
import sys
import logging

# 添加当前目录到Python路径
sys.path.append('.')

# 导入直接的日志模块
from src.utils.direct_logger import get_module_logger, init_log_directories

def test_chinese_logging():
    """测试中文日志显示是否正常"""
    # 初始化日志目录
    init_log_directories()
    
    # 获取测试日志记录器
    logger = get_module_logger("chinese_test")
    
    # 记录中文日志
    logger.info("这是一条中文日志信息")
    logger.info("测试中文字符: 你好，世界！")
    logger.info("测试特殊字符: !@#$%^&*()_+-={}[]|\\:;\"'<>,.?/~`")
    logger.info("测试Emoji: 😀 🎉 🚀 🔥 👍")
    logger.info("测试长文本: " + "测试" * 50)
    
    # 测试不同级别的日志
    logger.debug("这是一条DEBUG级别的中文日志")
    logger.info("这是一条INFO级别的中文日志")
    logger.warning("这是一条WARNING级别的中文日志")
    logger.error("这是一条ERROR级别的中文日志")
    logger.critical("这是一条CRITICAL级别的中文日志")
    
    print("中文日志测试完成，请检查 runtime_logs/chinese_test.log 文件")

if __name__ == "__main__":
    test_chinese_logging()
