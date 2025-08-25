"""
日志系统演示脚本

本脚本演示了日志系统的各种功能，包括：
1. 基本日志记录
2. 不同级别的日志
3. 中文日志支持
4. 日志轮转
5. 性能指标记录
"""

import os
import sys
import time
import random
import threading
import requests
from datetime import datetime

# 添加当前目录到Python路径
sys.path.append('.')

# 导入直接的日志模块
from src.utils.direct_logger import get_module_logger, init_log_directories

# 创建演示用的日志记录器
demo_logger = get_module_logger("demo")
api_logger = get_module_logger("demo_api")
perf_logger = get_module_logger("demo_performance")
error_logger = get_module_logger("demo_error")

def demo_basic_logging():
    """演示基本日志记录"""
    demo_logger.info("=" * 50)
    demo_logger.info("基本日志记录演示")
    demo_logger.info("=" * 50)
    
    # 记录不同级别的日志
    demo_logger.debug("这是一条DEBUG级别的日志消息")
    demo_logger.info("这是一条INFO级别的日志消息")
    demo_logger.warning("这是一条WARNING级别的日志消息")
    demo_logger.error("这是一条ERROR级别的日志消息")
    demo_logger.critical("这是一条CRITICAL级别的日志消息")
    
    # 记录中文日志
    demo_logger.info("中文日志支持演示：你好，世界！")
    demo_logger.info("特殊字符支持：!@#$%^&*()_+-={}[]|\\:;\"'<>,.?/~`")
    demo_logger.info("Emoji支持：😀 🎉 🚀 🔥 👍")
    
    print("基本日志记录演示完成，查看 runtime_logs/demo.log 文件")

def demo_api_logging():
    """演示API日志记录"""
    api_logger.info("=" * 50)
    api_logger.info("API日志记录演示")
    api_logger.info("=" * 50)
    
    # 模拟API请求
    url = "https://httpbin.org/post"
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Demo/1.0"
    }
    data = {
        "name": "测试用户",
        "action": "日志演示",
        "timestamp": datetime.now().isoformat()
    }
    
    api_logger.info(f"发送请求到: {url}")
    api_logger.debug(f"请求头: {headers}")
    api_logger.debug(f"请求体: {data}")
    
    try:
        response = requests.post(url, json=data, headers=headers)
        
        api_logger.debug(f"响应状态码: {response.status_code}")
        api_logger.debug(f"响应头: {dict(response.headers)}")
        api_logger.debug(f"响应体: {response.text[:200]}...")
        
        if response.status_code == 200:
            api_logger.info("API请求成功")
        else:
            api_logger.error(f"API请求失败: {response.status_code}")
    except Exception as e:
        api_logger.error(f"API请求异常: {str(e)}")
    
    print("API日志记录演示完成，查看 runtime_logs/demo_api.log 文件")

def demo_performance_logging():
    """演示性能日志记录"""
    perf_logger.info("=" * 50)
    perf_logger.info("性能日志记录演示")
    perf_logger.info("=" * 50)
    
    # 模拟一些耗时操作并记录性能指标
    for i in range(5):
        operation_name = f"操作_{i+1}"
        perf_logger.info(f"开始执行 {operation_name}")
        
        start_time = time.time()
        # 模拟耗时操作
        time.sleep(random.uniform(0.1, 0.5))
        end_time = time.time()
        
        execution_time = end_time - start_time
        perf_logger.info(f"{operation_name} 执行时间: {execution_time:.3f} 秒")
        
        # 记录一些随机的性能指标
        memory_usage = random.randint(100, 500)
        cpu_usage = random.uniform(5, 30)
        perf_logger.info(f"{operation_name} 内存使用: {memory_usage} MB")
        perf_logger.info(f"{operation_name} CPU使用率: {cpu_usage:.1f}%")
    
    # 记录总结信息
    perf_logger.info("性能测试完成")
    perf_logger.info(f"总共执行了 5 个操作")
    
    print("性能日志记录演示完成，查看 runtime_logs/demo_performance.log 文件")

def demo_error_handling():
    """演示错误处理和日志记录"""
    error_logger.info("=" * 50)
    error_logger.info("错误处理和日志记录演示")
    error_logger.info("=" * 50)
    
    # 演示捕获和记录异常
    try:
        error_logger.info("尝试执行可能出错的操作")
        # 故意引发异常
        result = 10 / 0
    except Exception as e:
        error_logger.error(f"操作失败: {str(e)}")
        import traceback
        error_logger.error(f"异常堆栈: {traceback.format_exc()}")
    
    # 演示条件错误记录
    for i in range(5):
        value = random.randint(0, 10)
        if value < 3:
            error_logger.warning(f"值 {value} 低于阈值 3")
        elif value > 7:
            error_logger.warning(f"值 {value} 高于阈值 7")
        else:
            error_logger.info(f"值 {value} 在正常范围内")
    
    print("错误处理和日志记录演示完成，查看 runtime_logs/demo_error.log 文件")

def demo_concurrent_logging():
    """演示并发日志记录"""
    demo_logger.info("=" * 50)
    demo_logger.info("并发日志记录演示")
    demo_logger.info("=" * 50)
    
    def worker(worker_id):
        """工作线程函数"""
        worker_logger = get_module_logger(f"worker_{worker_id}")
        worker_logger.info(f"工作线程 {worker_id} 启动")
        
        for i in range(3):
            worker_logger.info(f"工作线程 {worker_id} 执行任务 {i+1}")
            time.sleep(random.uniform(0.1, 0.3))
        
        worker_logger.info(f"工作线程 {worker_id} 完成")
    
    # 创建多个线程
    threads = []
    for i in range(3):
        thread = threading.Thread(target=worker, args=(i+1,))
        threads.append(thread)
        thread.start()
    
    # 等待所有线程完成
    for thread in threads:
        thread.join()
    
    demo_logger.info("所有工作线程已完成")
    print("并发日志记录演示完成，查看 runtime_logs/worker_*.log 文件")

def main():
    """主函数"""
    print("开始日志系统演示...")
    
    # 确保日志目录存在
    init_log_directories()
    
    # 演示基本日志记录
    demo_basic_logging()
    
    # 演示API日志记录
    demo_api_logging()
    
    # 演示性能日志记录
    demo_performance_logging()
    
    # 演示错误处理和日志记录
    demo_error_handling()
    
    # 演示并发日志记录
    demo_concurrent_logging()
    
    print("\n日志系统演示完成，请查看 runtime_logs 目录下的日志文件")

if __name__ == "__main__":
    main()
