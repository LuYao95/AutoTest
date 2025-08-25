import time
import json
from locust import HttpUser, task, between, events
from typing import Dict, List, Any, Optional
import logging
import pandas as pd
from datetime import datetime
import os

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)s - %(name)s - %(levelname)s - %(message)s')
# 已由logger_config导入
# logger = logging.getLogger(__name__)

# 存储错误响应的列表
error_responses = []

# 创建保存结果的目录
if not os.path.exists("results"):
    os.makedirs("results")

@events.request.add_listener
def request_handler(request_type, name, response_time, response_length, exception, **kwargs):
    """
    请求事件监听器，记录每个请求的详细信息
    """
    if exception:
        # 记录异常请求
        error_data = {
            "request_type": request_type,
            "name": name,
            "response_time": response_time,
            "exception": str(exception),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f"),
        }
        
        # 如果有响应内容，也记录下来
        response = kwargs.get("response")
        if response:
            try:
                error_data["status_code"] = response.status_code
                error_data["response_text"] = response.text[:500]  # 限制长度
            except Exception as e:
                error_data["response_error"] = str(e)
        
        error_responses.append(error_data)
        logger.error(f"请求异常: {error_data}")

@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """测试开始时的处理函数"""
    logger.info("性能测试开始")

@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """测试结束时的处理函数，生成详细的错误报告"""
    logger.info("性能测试结束，正在生成报告...")
    
    # 生成时间戳用于文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 保存错误响应到CSV文件
    if error_responses:
        df = pd.DataFrame(error_responses)
        error_file = f"results/error_responses_{timestamp}.csv"
        df.to_csv(error_file, index=False, encoding='utf-8')
        logger.info(f"错误响应已保存到 {error_file}")
    else:
        logger.info("测试过程中没有发现错误")

class PerformanceTestUser(HttpUser):
    """
    性能测试用户类，定义用户行为
    """
    # 请求之间的等待时间(秒)，可以根据需要调整
    wait_time = between(1, 3)
    
    # 可以在这里设置基本的请求头
    def setup(self):
        self.client.headers = {
            "Content-Type": "application/json",
            "User-Agent": "Locust Performance Test"
        }
    
    @task(3)  # 权重为3，表示这个任务被执行的频率相对较高
    def get_endpoint(self):
        """测试GET请求的任务"""
        # 添加自定义请求参数
        params = {"param1": "value1", "param2": "value2"}
        
        with self.client.get("/api/endpoint", params=params, catch_response=True) as response:
            # 记录详细的请求和响应信息用于调试
            request_info = {
                "method": "GET",
                "url": response.request.url,
                "params": params,
                "headers": dict(response.request.headers)
            }
            
            response_info = {
                "status_code": response.status_code,
                "response_time_ms": response.elapsed.total_seconds() * 1000
            }
            
            # 记录调试信息
            logger.debug(f"请求: {request_info}")
            logger.debug(f"响应: {response_info}")
            
            # 验证响应
            try:
                if response.status_code == 200:
                    # 尝试解析JSON响应
                    json_response = response.json()
                    # 可以在这里添加更多的响应验证逻辑
                    response.success()
                else:
                    error_msg = f"请求失败: 状态码 {response.status_code}"
                    logger.warning(error_msg)
                    response.failure(error_msg)
            except Exception as e:
                error_msg = f"响应处理异常: {str(e)}"
                logger.error(error_msg)
                response.failure(error_msg)
    
    @task(1)  # 权重为1，表示这个任务被执行的频率相对较低
    def post_endpoint(self):
        """测试POST请求的任务"""
        # 请求体数据
        payload = {
            "key1": "value1",
            "key2": "value2",
            "timestamp": time.time()
        }
        
        with self.client.post("/api/endpoint", json=payload, catch_response=True) as response:
            # 记录详细的请求和响应信息
            request_info = {
                "method": "POST",
                "url": response.request.url,
                "payload": payload,
                "headers": dict(response.request.headers)
            }
            
            response_info = {
                "status_code": response.status_code,
                "response_time_ms": response.elapsed.total_seconds() * 1000
            }
            
            # 记录调试信息
            logger.debug(f"请求: {request_info}")
            logger.debug(f"响应: {response_info}")
            
            # 验证响应
            try:
                if response.status_code in [200, 201]:
                    # 尝试解析JSON响应
                    json_response = response.json()
                    # 可以在这里添加更多的响应验证逻辑
                    response.success()
                else:
                    error_msg = f"请求失败: 状态码 {response.status_code}"
                    logger.warning(error_msg)
                    response.failure(error_msg)
            except Exception as e:
                error_msg = f"响应处理异常: {str(e)}"
                logger.error(error_msg)
                response.failure(error_msg)

# 如果直接运行此文件，则启动Locust
if __name__ == "__main__":
    # 这里可以添加命令行参数
    import sys
    sys.argv = ["locust", "-f", __file__]
    from locust.main import main
    main()
