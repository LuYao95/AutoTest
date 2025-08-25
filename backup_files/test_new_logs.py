"""
测试新的日志目录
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

def main():
    """主函数"""
    print("开始测试新的日志目录...")
    
    # 获取各模块的日志记录器
    modules = [
        "token_manager",
        "token_storage",
        "futures_position",
        "futures_order",
        "futures_market_price",
        "futures_trading_advanced"
    ]
    
    # 记录测试日志
    for module_name in modules:
        module_logger = get_logger(module_name)
        module_logger.debug(f"{module_name} - 这是一条测试日志消息")
        module_logger.info(f"{module_name} - 这是一条测试日志消息")
        module_logger.warning(f"{module_name} - 这是一条测试日志消息")
        module_logger.error(f"{module_name} - 这是一条测试日志消息")
        print(f"已为模块 {module_name} 记录测试日志")
    
    # 检查日志文件
    print("\n检查日志文件:")
    log_files = [
        "new_logs/token_manager.log",
        "new_logs/token_storage.log",
        "new_logs/futures_position.log",
        "new_logs/futures_order.log",
        "new_logs/futures_market.log",
        "new_logs/futures_trading_advanced.log"
    ]
    
    for log_file in log_files:
        if os.path.exists(log_file):
            size = os.path.getsize(log_file)
            print(f"日志文件 {log_file} 存在，大小: {size} 字节")
            
            # 显示文件内容
            if size > 0:
                print(f"  文件内容:")
                with open(log_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    for i, line in enumerate(lines[:5]):
                        print(f"  {i+1}: {line.strip()}")
                    if len(lines) > 5:
                        print(f"  ... 共 {len(lines)} 行")
        else:
            print(f"日志文件 {log_file} 不存在")
    
    print("\n测试完成")

if __name__ == "__main__":
    main()
