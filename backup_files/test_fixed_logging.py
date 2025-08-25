"""
测试修复后的日志功能
"""

import os
import sys
import logging
import subprocess
from datetime import datetime

# 添加当前目录到Python路径
sys.path.append('.')

# 导入直接的日志模块
from src.utils.direct_logger import get_module_logger, init_log_directories

def test_logging():
    """测试基本日志功能"""
    # 初始化日志目录
    init_log_directories()
    
    # 获取测试日志记录器
    logger = get_module_logger("test_logging")
    
    # 记录不同级别的日志
    logger.debug("这是一条DEBUG级别的日志消息")
    logger.info("这是一条INFO级别的日志消息")
    logger.warning("这是一条WARNING级别的日志消息")
    logger.error("这是一条ERROR级别的日志消息")
    logger.critical("这是一条CRITICAL级别的日志消息")
    
    # 记录中文日志
    logger.info("这是一条中文日志信息")
    logger.info("测试特殊字符: !@#$%^&*()_+-={}[]|\\:;\"'<>,.?/~`")
    logger.info("测试Emoji: 😀 🎉 🚀 🔥 👍")
    
    print("基本日志测试完成")

def test_module_loggers():
    """测试各模块的日志记录器"""
    # 模块列表
    modules = [
        "token_manager",
        "token_storage",
        "futures_position",
        "futures_order",
        "futures_market_price",
        "futures_trading_advanced",
        "locust",
        "main"
    ]
    
    # 记录测试日志
    for module_name in modules:
        # 获取模块日志记录器
        module_logger = get_module_logger(module_name)
        
        # 记录测试日志
        module_logger.debug(f"{module_name} - 这是一条DEBUG级别的测试日志消息")
        module_logger.info(f"{module_name} - 这是一条INFO级别的测试日志消息")
        module_logger.warning(f"{module_name} - 这是一条WARNING级别的测试日志消息")
        module_logger.error(f"{module_name} - 这是一条ERROR级别的测试日志消息")
        
        print(f"已为模块 {module_name} 记录测试日志")

def test_fatigue_test():
    """测试疲劳测试的日志记录"""
    # 运行疲劳测试
    cmd = ["python", "run_simple.py", "--mode", "fatigue", "--users", "1", "--spawn-rate", "1", "--run-time", "3s"]
    
    print(f"运行命令: {' '.join(cmd)}")
    
    # 执行命令
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    stdout, stderr = process.communicate()
    
    # 打印输出
    if stdout:
        print("标准输出:")
        print(stdout)
    
    if stderr:
        print("标准错误:")
        print(stderr)
    
    print(f"命令执行完成，退出码: {process.returncode}")

def check_log_files():
    """检查日志文件"""
    log_dir = "runtime_logs"
    
    print(f"检查日志目录: {log_dir}")
    
    # 遍历日志目录
    for root, dirs, files in os.walk(log_dir):
        for file in files:
            if file.endswith(".log"):
                file_path = os.path.join(root, file)
                file_size = os.path.getsize(file_path)
                print(f"日志文件: {file_path}, 大小: {file_size} 字节")
                
                # 如果文件不为空，显示前几行内容
                if file_size > 0:
                    print("  文件内容预览:")
                    with open(file_path, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        for i, line in enumerate(lines[:5]):
                            print(f"  {i+1}: {line.strip()}")
                        if len(lines) > 5:
                            print(f"  ... 共 {len(lines)} 行")

def main():
    """主函数"""
    print("开始测试修复后的日志功能...")
    
    # 测试基本日志功能
    print("\n=== 测试基本日志功能 ===")
    test_logging()
    
    # 测试各模块的日志记录器
    print("\n=== 测试各模块的日志记录器 ===")
    test_module_loggers()
    
    # 测试疲劳测试的日志记录
    print("\n=== 测试疲劳测试的日志记录 ===")
    test_fatigue_test()
    
    # 检查日志文件
    print("\n=== 检查日志文件 ===")
    check_log_files()
    
    print("\n所有测试完成")

if __name__ == "__main__":
    main()