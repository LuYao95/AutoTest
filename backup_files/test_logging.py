"""
测试日志记录功能
"""

import logging
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)
import os

def setup_logger(name, log_file, level=logging.INFO):
    """设置日志记录器"""
    # 创建日志记录器
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # 创建文件处理器
    file_handler = logging.FileHandler(log_file, mode='w')
    file_handler.setLevel(level)
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    
    # 创建格式化器
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # 添加处理器到记录器
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger

def main():
    """主函数"""
    # 清空或创建测试日志文件
    test_log_file = "test_logging.log"
    with open(test_log_file, 'w') as f:
        f.write("")
    
    # 设置日志记录器
    logger = setup_logger("TestLogger", test_log_file, level=logging.DEBUG)
    
    # 记录不同级别的日志
    logger.debug("这是一条DEBUG级别的日志消息")
    logger.info("这是一条INFO级别的日志消息")
    logger.warning("这是一条WARNING级别的日志消息")
    logger.error("这是一条ERROR级别的日志消息")
    logger.critical("这是一条CRITICAL级别的日志消息")
    
    # 检查日志文件是否存在且有内容
    if os.path.exists(test_log_file) and os.path.getsize(test_log_file) > 0:
        print(f"日志记录成功，请查看 {test_log_file} 文件")
        with open(test_log_file, 'r') as f:
            print("\n日志文件内容:")
            print(f.read())
    else:
        print(f"日志记录失败，{test_log_file} 文件为空或不存在")

if __name__ == "__main__":
    main()
