"""
测试新的日志配置
"""

import os
import sys
import logging

# 添加当前目录到Python路径
sys.path.append('.')

# 导入日志配置模块
from src.utils.logger_config import get_logger, init_logging

# 初始化日志配置
init_logging(level=logging.DEBUG)

# 获取日志记录器
logger = get_logger(__name__)

def test_logging():
    """测试日志记录"""
    # 记录不同级别的日志
    logger.debug("这是一条DEBUG级别的日志消息")
    logger.info("这是一条INFO级别的日志消息")
    logger.warning("这是一条WARNING级别的日志消息")
    logger.error("这是一条ERROR级别的日志消息")
    logger.critical("这是一条CRITICAL级别的日志消息")

def test_module_loggers():
    """测试各模块的日志记录器"""
    modules = [
        "token_manager",
        "token_storage",
        "futures_position",
        "futures_order",
        "futures_market_price",
        "futures_trading_advanced"
    ]
    
    for module_name in modules:
        module_logger = get_logger(module_name)
        module_logger.debug(f"{module_name} - 这是一条DEBUG级别的测试日志消息")
        module_logger.info(f"{module_name} - 这是一条INFO级别的测试日志消息")
        module_logger.warning(f"{module_name} - 这是一条WARNING级别的测试日志消息")
        module_logger.error(f"{module_name} - 这是一条ERROR级别的测试日志消息")
        print(f"已为模块 {module_name} 记录测试日志")

def verify_log_files():
    """验证日志文件是否有内容"""
    log_files = [
        "logs/token_manager.log",
        "logs/token_storage.log",
        "logs/futures_position.log",
        "logs/futures_order.log",
        "logs/futures_market.log",
        "logs/futures_trading_advanced.log"
    ]
    
    for log_file in log_files:
        if os.path.exists(log_file) and os.path.getsize(log_file) > 0:
            print(f"日志文件 {log_file} 验证成功，有内容")
            # 显示前5行内容
            with open(log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                print(f"  前{min(5, len(lines))}行内容:")
                for i, line in enumerate(lines[:5]):
                    print(f"  {i+1}: {line.strip()}")
        else:
            print(f"日志文件 {log_file} 验证失败，为空或不存在")

def main():
    """主函数"""
    print("开始测试新的日志配置...")
    
    # 测试日志记录
    test_logging()
    
    # 测试各模块的日志记录器
    test_module_loggers()
    
    # 验证日志文件
    print("\n验证日志文件:")
    verify_log_files()
    
    print("\n测试完成。")

if __name__ == "__main__":
    main()
