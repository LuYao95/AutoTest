"""
修复日志记录问题
"""

import os
import sys
import logging
import shutil

# 添加当前目录到Python路径
sys.path.append('.')

def setup_logger(name, log_file=None):
    """设置日志记录器"""
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)
    
    # 创建格式化器
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    console_handler.setFormatter(formatter)
    
    # 添加处理器到记录器
    logger.addHandler(console_handler)
    
    # 如果指定了日志文件，创建文件处理器
    if log_file:
        # 确保日志目录存在
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # 创建文件处理器
        file_handler = logging.FileHandler(log_file, mode='w', encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger

def main():
    """主函数"""
    # 设置日志记录器
    logger = setup_logger("fix_logger", "fix_logger.log")
    
    logger.info("开始修复日志记录问题...")
    
    # 创建新的日志目录
    if not os.path.exists("new_logs"):
        os.makedirs("new_logs")
        logger.info("创建了新的日志目录: new_logs")
    
    # 测试各模块的日志记录
    modules = [
        "token_manager",
        "token_storage",
        "futures_position",
        "futures_order",
        "futures_market_price",
        "futures_trading_advanced"
    ]
    
    for module_name in modules:
        # 创建日志文件
        log_file = f"new_logs/{module_name.replace('_price', '')}.log"
        
        # 设置日志记录器
        module_logger = setup_logger(module_name, log_file)
        
        # 记录测试日志
        module_logger.debug(f"{module_name} - 这是一条DEBUG级别的测试日志消息")
        module_logger.info(f"{module_name} - 这是一条INFO级别的测试日志消息")
        module_logger.warning(f"{module_name} - 这是一条WARNING级别的测试日志消息")
        module_logger.error(f"{module_name} - 这是一条ERROR级别的测试日志消息")
        
        logger.info(f"为模块 {module_name} 创建了日志文件: {log_file}")
    
    # 检查日志文件
    logger.info("检查日志文件:")
    for module_name in modules:
        log_file = f"new_logs/{module_name.replace('_price', '')}.log"
        if os.path.exists(log_file):
            size = os.path.getsize(log_file)
            logger.info(f"日志文件 {log_file} 存在，大小: {size} 字节")
        else:
            logger.error(f"日志文件 {log_file} 不存在")
    
    logger.info("修复完成")

if __name__ == "__main__":
    main()
