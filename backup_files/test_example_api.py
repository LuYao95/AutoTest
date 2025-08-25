"""
针对示例API的Locust测试脚本
"""

import time
import json
import logging
from locust import HttpUser, task, between, events
from typing import Dict, List, Any, Optional

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)s - %(name)s - %(levelname)s - %(message)s')
# 已由logger_config导入
# logger = logging.getLogger(__name__)

# 存储错误响应的列表
error_responses = []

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

class ExampleApiUser(HttpUser):
    """
    示例API测试用户
    """
    wait_time = between(1, 3)
    
    def on_start(self):
        """用户开始测试时执行"""
        logger.info("用户开始测试")
    
    @task(3)
    def get_all_users(self):
        """获取所有用户"""
        with self.client.get("/api/users", catch_response=True) as response:
            try:
                if response.status_code == 200:
                    json_response = response.json()
                    users_count = json_response.get("count", 0)
                    logger.debug(f"获取到 {users_count} 个用户")
                    response.success()
                else:
                    error_msg = f"获取用户失败: 状态码 {response.status_code}"
                    logger.warning(error_msg)
                    response.failure(error_msg)
            except Exception as e:
                error_msg = f"处理响应异常: {str(e)}"
                logger.error(error_msg)
                response.failure(error_msg)
    
    @task(2)
    def get_single_user(self):
        """获取单个用户"""
        user_id = self.get_random_user_id()
        with self.client.get(f"/api/users/{user_id}", catch_response=True) as response:
            try:
                if response.status_code == 200:
                    json_response = response.json()
                    user = json_response.get("user", {})
                    logger.debug(f"获取到用户: {user.get('name')}")
                    response.success()
                elif response.status_code == 404:
                    logger.debug(f"用户 {user_id} 不存在")
                    response.success()  # 404对于不存在的用户是正常的
                else:
                    error_msg = f"获取用户 {user_id} 失败: 状态码 {response.status_code}"
                    logger.warning(error_msg)
                    response.failure(error_msg)
            except Exception as e:
                error_msg = f"处理响应异常: {str(e)}"
                logger.error(error_msg)
                response.failure(error_msg)
    
    @task(1)
    def create_user(self):
        """创建用户"""
        payload = {
            "name": f"测试用户_{int(time.time())}",
            "email": f"test_{int(time.time())}@example.com"
        }
        
        with self.client.post("/api/users", json=payload, catch_response=True) as response:
            try:
                if response.status_code == 201:
                    json_response = response.json()
                    user = json_response.get("user", {})
                    logger.debug(f"创建用户成功: {user.get('name')}")
                    response.success()
                else:
                    error_msg = f"创建用户失败: 状态码 {response.status_code}"
                    logger.warning(error_msg)
                    response.failure(error_msg)
            except Exception as e:
                error_msg = f"处理响应异常: {str(e)}"
                logger.error(error_msg)
                response.failure(error_msg)
    
    @task(5)
    def health_check(self):
        """健康检查"""
        with self.client.get("/api/health", catch_response=True) as response:
            try:
                if response.status_code == 200:
                    json_response = response.json()
                    status = json_response.get("status")
                    logger.debug(f"健康检查: {status}")
                    response.success()
                else:
                    error_msg = f"健康检查失败: 状态码 {response.status_code}"
                    logger.warning(error_msg)
                    response.failure(error_msg)
            except Exception as e:
                error_msg = f"处理响应异常: {str(e)}"
                logger.error(error_msg)
                response.failure(error_msg)
    
    @task(1)
    def slow_endpoint(self):
        """测试慢接口"""
        with self.client.get("/api/slow", catch_response=True) as response:
            try:
                if response.status_code == 200:
                    json_response = response.json()
                    delay = json_response.get("delay")
                    logger.debug(f"慢接口响应: 延迟 {delay} 秒")
                    response.success()
                else:
                    error_msg = f"慢接口请求失败: 状态码 {response.status_code}"
                    logger.warning(error_msg)
                    response.failure(error_msg)
            except Exception as e:
                error_msg = f"处理响应异常: {str(e)}"
                logger.error(error_msg)
                response.failure(error_msg)
    
    def get_random_user_id(self):
        """获取随机用户ID"""
        import random
        return random.randint(1, 5)  # 包括不存在的ID，测试404情况
