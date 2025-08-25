"""
修复日志记录问题
"""

import os
import logging
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)
import sys

def reset_log_files():
    """重置所有日志文件"""
    log_files = [
        "token_manager.log",
        "token_storage.log",
        "futures_position.log",
        "futures_order.log",
        "futures_trading_advanced.log"
    ]
    
    for log_file in log_files:
        # 重置日志文件
        with open(log_file, 'w') as f:
            f.write("")
        print(f"已重置日志文件: {log_file}")

def setup_root_logger():
    """设置根日志记录器"""
    # 配置根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)
    
    print("已配置根日志记录器")

def setup_module_loggers():
    """设置各模块的日志记录器"""
    modules = {
        "token_manager": "token_manager.log",
        "token_storage": "token_storage.log",
        "futures_position": "futures_position.log",
        "futures_order": "futures_order.log",
        "futures_trading_advanced": "futures_trading_advanced.log"
    }
    
    for module_name, log_file in modules.items():
        # 创建日志记录器
        logger = logging.getLogger(module_name)
        logger.setLevel(logging.DEBUG)
        
        # 创建文件处理器
        file_handler = logging.FileHandler(log_file, mode='w')
        file_handler.setLevel(logging.DEBUG)
        
        # 创建格式化器
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        
        # 添加处理器到记录器
        logger.addHandler(file_handler)
        
        print(f"已配置模块日志记录器: {module_name} -> {log_file}")

def test_logging():
    """测试日志记录"""
    modules = [
        "token_manager",
        "token_storage",
        "futures_position",
        "futures_order",
        "futures_trading_advanced"
    ]
    
    for module_name in modules:
        logger = logging.getLogger(module_name)
        logger.debug(f"{module_name} - 这是一条DEBUG级别的测试日志消息")
        logger.info(f"{module_name} - 这是一条INFO级别的测试日志消息")
        logger.warning(f"{module_name} - 这是一条WARNING级别的测试日志消息")
        logger.error(f"{module_name} - 这是一条ERROR级别的测试日志消息")
        print(f"已为模块 {module_name} 记录测试日志")

def verify_log_files():
    """验证日志文件是否有内容"""
    log_files = [
        "token_manager.log",
        "token_storage.log",
        "futures_position.log",
        "futures_order.log",
        "futures_trading_advanced.log"
    ]
    
    for log_file in log_files:
        if os.path.exists(log_file) and os.path.getsize(log_file) > 0:
            print(f"日志文件 {log_file} 验证成功，有内容")
            # 显示前5行内容
            with open(log_file, 'r') as f:
                lines = f.readlines()
                print(f"  前{min(5, len(lines))}行内容:")
                for i, line in enumerate(lines[:5]):
                    print(f"  {i+1}: {line.strip()}")
        else:
            print(f"日志文件 {log_file} 验证失败，为空或不存在")

def main():
    """主函数"""
    print("开始修复日志记录问题...")
    
    # 重置日志文件
    reset_log_files()
    
    # 设置根日志记录器
    setup_root_logger()
    
    # 设置各模块的日志记录器
    setup_module_loggers()
    
    # 测试日志记录
    test_logging()
    
    # 验证日志文件
    print("\n验证日志文件:")
    verify_log_files()
    
    print("\n日志修复完成。请在代码中确保使用正确的日志记录器名称，例如：")
    print("  logger = logging.getLogger(__name__)")
    print("  logger.debug('这是一条日志消息')")

if __name__ == "__main__":
    main()
