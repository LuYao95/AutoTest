#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试增强版日志系统
"""

import os
import time
import json
import requests
from src.utils.enhanced_logger import (
    get_enhanced_logger, 
    log_exception, 
    log_api_request, 
    log_api_response
)

# 获取测试日志记录器
logger = get_enhanced_logger("test_enhanced_logger")

def test_basic_logging():
    """测试基本日志功能"""
    logger.info("=== 测试基本日志功能 ===")
    logger.debug("这是一条调试日志")
    logger.info("这是一条信息日志")
    logger.warning("这是一条警告日志")
    logger.error("这是一条错误日志")
    logger.critical("这是一条严重错误日志")
    
    # 中文日志测试
    logger.info("测试中文日志记录")
    logger.error("测试中文错误日志记录")

def test_exception_logging():
    """测试异常日志功能"""
    logger.info("=== 测试异常日志功能 ===")
    
    # 测试带堆栈跟踪的异常
    try:
        result = 1 / 0
    except Exception as e:
        log_exception(logger, "除零异常测试", e)
    
    # 测试不带堆栈跟踪的异常
    try:
        value = int("abc")
    except Exception as e:
        log_exception(logger, "类型转换异常测试", e, include_traceback=False)
    
    # 测试嵌套异常
    try:
        try:
            data = json.loads("invalid json")
        except Exception as inner_e:
            raise ValueError(f"JSON解析失败") from inner_e
    except Exception as e:
        log_exception(logger, "嵌套异常测试", e)

def test_api_logging():
    """测试API日志功能"""
    logger.info("=== 测试API日志功能 ===")
    
    # 测试API请求日志
    url = "https://httpbin.org/post"
    headers = {
        "Content-Type": "application/json",
        "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyIjoiYWRtaW4ifQ.3HF7UDaGAF1nWcPGZl9JQ9XQTBqXFIiyAZtpDxHUkmM"
    }
    data = {
        "name": "测试用户",
        "age": 30,
        "nested": {
            "field1": "value1",
            "field2": [1, 2, 3]
        }
    }
    
    # 记录请求
    log_api_request(logger, "POST", url, headers=headers, data=data)
    
    # 发送请求
    try:
        response = requests.post(url, headers=headers, json=data)
        
        # 记录响应
        log_api_response(logger, response)
    except Exception as e:
        log_exception(logger, "API请求失败", e)
    
    # 测试错误响应
    try:
        error_url = "https://httpbin.org/status/500"
        log_api_request(logger, "GET", error_url)
        error_response = requests.get(error_url)
        log_api_response(logger, error_response)
    except Exception as e:
        log_exception(logger, "错误API请求失败", e)

def check_log_files():
    """检查日志文件是否正确创建"""
    logger.info("=== 检查日志文件 ===")
    
    normal_log = "runtime_logs/normal/test_enhanced_logger.log"
    error_log = "runtime_logs/error/test_enhanced_logger_error.log"
    
    if os.path.exists(normal_log):
        size = os.path.getsize(normal_log)
        logger.info(f"正常日志文件存在，大小: {size} 字节")
    else:
        logger.error(f"正常日志文件不存在: {normal_log}")
    
    if os.path.exists(error_log):
        size = os.path.getsize(error_log)
        logger.info(f"错误日志文件存在，大小: {size} 字节")
    else:
        logger.error(f"错误日志文件不存在: {error_log}")

def main():
    """主测试函数"""
    logger.info("开始测试增强版日志系统")
    
    # 运行测试
    test_basic_logging()
    time.sleep(1)  # 确保日志写入文件
    
    test_exception_logging()
    time.sleep(1)  # 确保日志写入文件
    
    test_api_logging()
    time.sleep(1)  # 确保日志写入文件
    
    check_log_files()
    
    logger.info("增强版日志系统测试完成")

if __name__ == "__main__":
    main()
