"""
测试增强的日志功能
"""

import os
import sys
import time
import json
import logging
import requests
from datetime import datetime

# 添加当前目录到Python路径
sys.path.append('.')

# 导入日志配置模块
from src.utils.logger_config import get_logger, init_logging, setup_logger, setup_daily_logger, clear_logs
from src.utils.log_formatter import ColoredFormatter, JsonFormatter, RequestResponseFormatter, log_request_response, setup_formatters

def test_basic_logging():
    """测试基本日志功能"""
    print("\n=== 测试基本日志功能 ===")
    
    # 初始化日志配置
    init_logging(level=logging.DEBUG)
    
    # 获取日志记录器
    logger = get_logger("test_basic")
    
    # 记录不同级别的日志
    logger.debug("这是一条DEBUG级别的日志消息")
    logger.info("这是一条INFO级别的日志消息")
    logger.warning("这是一条WARNING级别的日志消息")
    logger.error("这是一条ERROR级别的日志消息")
    logger.critical("这是一条CRITICAL级别的日志消息")
    
    # 记录包含异常的日志
    try:
        1/0
    except Exception as e:
        logger.exception("发生异常: %s", e)
    
    print("基本日志测试完成")

def test_rotating_logs():
    """测试日志轮转功能"""
    print("\n=== 测试日志轮转功能 ===")
    
    # 设置按大小轮转的日志记录器
    size_logger = setup_logger(
        name="test_size_rotate",
        log_file="logs/test_size_rotate.log",
        level=logging.DEBUG,
        max_bytes=1024,  # 1KB，方便测试
        backup_count=3
    )
    
    # 写入足够多的日志以触发轮转
    print("写入足够多的日志以触发按大小轮转...")
    for i in range(100):
        size_logger.info("测试日志轮转 %s: %s", i, "x" * 50)
    
    # 设置按天轮转的日志记录器
    daily_logger = setup_daily_logger(
        name="test_daily_rotate",
        log_file="logs/test_daily_rotate.log",
        level=logging.DEBUG,
        backup_count=7
    )
    
    # 写入日志
    daily_logger.info("这是按天轮转的日志记录器的测试消息")
    
    # 检查日志文件
    print("\n检查日志文件:")
    log_files = os.listdir("logs")
    rotate_files = [f for f in log_files if f.startswith("test_size_rotate.log")]
    print(f"按大小轮转的日志文件: {rotate_files}")
    
    print("日志轮转测试完成")

def test_colored_logging():
    """测试彩色日志输出"""
    print("\n=== 测试彩色日志输出 ===")
    
    # 创建日志记录器
    logger = logging.getLogger("test_color")
    logger.setLevel(logging.DEBUG)
    
    # 清除已有的处理器
    for handler in logger.handlers:
        logger.removeHandler(handler)
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)
    
    # 设置彩色格式化器
    console_handler.setFormatter(ColoredFormatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    
    # 添加处理器到记录器
    logger.addHandler(console_handler)
    
    # 记录不同级别的日志
    logger.debug("这是一条彩色的DEBUG级别日志消息")
    logger.info("这是一条彩色的INFO级别日志消息")
    logger.warning("这是一条彩色的WARNING级别日志消息")
    logger.error("这是一条彩色的ERROR级别日志消息")
    logger.critical("这是一条彩色的CRITICAL级别日志消息")
    
    print("彩色日志测试完成")

def test_json_logging():
    """测试JSON格式日志输出"""
    print("\n=== 测试JSON格式日志输出 ===")
    
    # 创建日志记录器
    logger = logging.getLogger("test_json")
    logger.setLevel(logging.DEBUG)
    
    # 清除已有的处理器
    for handler in logger.handlers:
        logger.removeHandler(handler)
    
    # 创建文件处理器
    file_handler = logging.FileHandler("logs/test_json.log", mode='w', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    
    # 设置JSON格式化器
    file_handler.setFormatter(JsonFormatter())
    
    # 添加处理器到记录器
    logger.addHandler(file_handler)
    
    # 记录不同级别的日志
    logger.debug("这是一条JSON格式的DEBUG级别日志消息")
    logger.info("这是一条JSON格式的INFO级别日志消息")
    logger.warning("这是一条JSON格式的WARNING级别日志消息")
    logger.error("这是一条JSON格式的ERROR级别日志消息")
    
    # 记录包含异常的日志
    try:
        1/0
    except Exception as e:
        logger.exception("JSON格式的异常日志: %s", e)
    
    # 读取并显示JSON日志文件内容
    print("\nJSON日志文件内容:")
    with open("logs/test_json.log", 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            try:
                log_entry = json.loads(line)
                print(f"日志条目 {i+1}:")
                print(f"  时间戳: {log_entry.get('timestamp')}")
                print(f"  级别: {log_entry.get('level')}")
                print(f"  消息: {log_entry.get('message')}")
                if 'exception' in log_entry:
                    print(f"  异常类型: {log_entry['exception'].get('type')}")
                    print(f"  异常消息: {log_entry['exception'].get('message')}")
            except json.JSONDecodeError:
                print(f"无法解析JSON: {line}")
    
    print("JSON日志测试完成")

def test_request_response_logging():
    """测试请求响应日志记录"""
    print("\n=== 测试请求响应日志记录 ===")
    
    # 创建日志记录器
    logger = logging.getLogger("test_api")
    logger.setLevel(logging.DEBUG)
    
    # 清除已有的处理器
    for handler in logger.handlers:
        logger.removeHandler(handler)
    
    # 创建文件处理器
    file_handler = logging.FileHandler("logs/test_api.log", mode='w', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    
    # 设置请求响应格式化器
    file_handler.setFormatter(RequestResponseFormatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    
    # 添加处理器到记录器
    logger.addHandler(file_handler)
    
    # 模拟API请求
    try:
        # 准备请求信息
        request = {
            'method': 'GET',
            'url': 'https://httpbin.org/get',
            'headers': {
                'User-Agent': 'python-requests/2.28.1',
                'Accept': 'application/json'
            }
        }
        
        # 发送请求
        response = requests.get('https://httpbin.org/get', headers=request['headers'])
        
        # 准备响应信息
        response_info = {
            'status_code': response.status_code,
            'headers': dict(response.headers),
            'body': response.text
        }
        
        # 记录请求和响应
        log_request_response(
            logger,
            logging.INFO,
            "API请求成功",
            request=request,
            response=response_info
        )
    except Exception as e:
        logger.exception("API请求失败: %s", e)
    
    # 读取并显示API日志文件内容
    print("\nAPI日志文件内容:")
    with open("logs/test_api.log", 'r', encoding='utf-8') as f:
        print(f.read())
    
    print("请求响应日志测试完成")

def test_chinese_encoding():
    """测试中文编码"""
    print("\n=== 测试中文编码 ===")
    
    # 创建日志记录器
    logger = setup_logger(
        name="test_chinese",
        log_file="logs/test_chinese.log",
        level=logging.DEBUG
    )
    
    # 记录包含中文的日志
    logger.info("这是一条包含中文的日志消息")
    logger.info("测试特殊字符: !@#$%^&*()_+-={}[]|\\:;\"'<>,.?/~`")
    logger.info("测试Emoji: 😀 🎉 🚀 🔥 👍")
    
    # 读取并显示中文日志文件内容
    print("\n中文日志文件内容:")
    with open("logs/test_chinese.log", 'r', encoding='utf-8') as f:
        print(f.read())
    
    print("中文编码测试完成")

def test_log_cleanup():
    """测试日志清理功能"""
    print("\n=== 测试日志清理功能 ===")
    
    # 创建一些测试日志文件
    test_log_dir = "logs/test_cleanup"
    if not os.path.exists(test_log_dir):
        os.makedirs(test_log_dir)
    
    # 创建当前日志文件
    with open(os.path.join(test_log_dir, "current.log"), 'w', encoding='utf-8') as f:
        f.write("这是当前的日志文件")
    
    # 创建旧日志文件并修改时间戳
    old_log_path = os.path.join(test_log_dir, "old.log")
    with open(old_log_path, 'w', encoding='utf-8') as f:
        f.write("这是旧的日志文件")
    
    # 修改文件时间为10天前
    old_time = time.time() - 10 * 24 * 60 * 60
    os.utime(old_log_path, (old_time, old_time))
    
    # 清理旧日志文件
    from src.utils.log_cleanup import clean_logs
    print("\n清理前的日志文件:")
    print(os.listdir(test_log_dir))
    
    # 先执行dry run
    print("\n执行dry run:")
    clean_logs(test_log_dir, keep_days=7, dry_run=True)
    
    # 再执行实际清理
    print("\n执行实际清理:")
    clean_logs(test_log_dir, keep_days=7)
    
    print("\n清理后的日志文件:")
    print(os.listdir(test_log_dir))
    
    print("日志清理测试完成")

def main():
    """主函数"""
    print("开始测试增强的日志功能...")
    
    # 确保日志目录存在
    if not os.path.exists("logs"):
        os.makedirs("logs")
    
    # 测试基本日志功能
    test_basic_logging()
    
    # 测试日志轮转功能
    test_rotating_logs()
    
    # 测试彩色日志输出
    test_colored_logging()
    
    # 测试JSON格式日志输出
    test_json_logging()
    
    # 测试请求响应日志记录
    test_request_response_logging()
    
    # 测试中文编码
    test_chinese_encoding()
    
    # 测试日志清理功能
    test_log_cleanup()
    
    print("\n所有测试完成")

if __name__ == "__main__":
    main()
