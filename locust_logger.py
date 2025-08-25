"""
Locust事件日志记录器
"""

import logging
from locust import events
from src.utils.direct_logger import get_module_logger

# 获取Locust日志记录器
logger = get_module_logger("locust")

# 请求成功事件处理
def on_request_success(request_type, name, response_time, response_length, **kwargs):
    """记录请求成功事件"""
    logger.info(f"请求成功: {request_type} {name}, 响应时间: {response_time}ms, 响应长度: {response_length}")

# 请求失败事件处理
def on_request_failure(request_type, name, response_time, exception, **kwargs):
    """记录请求失败事件"""
    logger.error(f"请求失败: {request_type} {name}, 响应时间: {response_time}ms, 异常: {exception}")

# 测试开始事件处理
def on_test_start(environment, **kwargs):
    """记录测试开始事件"""
    logger.info(f"测试开始: 用户数: {environment.runner.target_user_count}, 运行时间: {environment.parsed_options.run_time}")

# 测试停止事件处理
def on_test_stop(environment, **kwargs):
    """记录测试停止事件"""
    logger.info(f"测试停止: 总请求数: {environment.stats.total.num_requests}, 失败请求数: {environment.stats.total.num_failures}")

# 初始化函数
def init():
    """初始化Locust事件日志记录器"""
    logger.info("Locust事件日志记录器已初始化")
    
    # 注册事件处理器
    try:
        events.request.add_listener(on_request_success)
        events.request_failure.add_listener(on_request_failure)
        events.test_start.add_listener(on_test_start)
        events.test_stop.add_listener(on_test_stop)
        logger.info("Locust事件处理器注册成功")
    except Exception as e:
        logger.error(f"注册Locust事件处理器失败: {e}")

# 导出函数
__all__ = ['init']
