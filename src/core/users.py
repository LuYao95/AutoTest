"""
期货交易用户类
"""

import logging
from locust import HttpUser, between

from src.core.user_tasks import OCPerformanceTaskSet, BSPerformanceTaskSet, OCFatigueTaskSet, BSFatigueTaskSet

# 配置日志
logger = logging.getLogger(__name__)

# 开平仓模式用户类
class OCPerformanceUser(HttpUser):
    """开平仓模式性能测试用户"""
    tasks = [OCPerformanceTaskSet]
    wait_time = between(1, 3)  # 短等待时间，提高并发

class OCFatigueUser(HttpUser):
    """开平仓模式疲劳测试用户"""
    tasks = [OCFatigueTaskSet]
    wait_time = between(30, 60)  # 长等待时间，减少并发

# 买卖模式用户类
class BSPerformanceUser(HttpUser):
    """买卖模式性能测试用户"""
    tasks = [BSPerformanceTaskSet]
    wait_time = between(1, 3)  # 短等待时间，提高并发

class BSFatigueUser(HttpUser):
    """买卖模式疲劳测试用户"""
    tasks = [BSFatigueTaskSet]
    wait_time = between(30, 60)  # 长等待时间，减少并发

# 兼容旧版本
class PerformanceTestUser(OCPerformanceUser):
    """兼容旧版本的性能测试用户"""
    pass

class FatigueTestUser(OCFatigueUser):
    """兼容旧版本的疲劳测试用户"""
    pass
