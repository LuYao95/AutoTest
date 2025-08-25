# -*- coding: utf-8 -*-
"""
Redis工具类
"""

import redis
import logging
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)
import time

# 导入环境配置
from src.config.env_config import get_db_config

# 配置日志
logger = logging.getLogger(__name__)

class RedisUtil:
    """Redis工具类"""
    
    def __init__(self, decode_responses=True):
        """
        初始化Redis连接
        
        参数:
        - decode_responses: 是否自动解码响应，默认True
        """
        # 获取Redis配置
        redis_config = get_db_config('redis')
        
        # 创建Redis连接
        self.redis = redis.Redis(
            host=redis_config.get('host'),
            port=redis_config.get('port'),
            password=redis_config.get('password'),
            db=redis_config.get('db', 0),
            decode_responses=decode_responses
        )
        logger.debug(f"Redis连接已创建: {redis_config.get('host')}:{redis_config.get('port')}")
    
    def get(self, key):
        """
        获取键值
        
        参数:
        - key: 键名
        
        返回:
        - 键值，如果不存在则返回None
        """
        try:
            value = self.redis.get(key)
            logger.debug(f"Redis GET: {key} = {value}")
            return value
        except Exception as e:
            logger.error(f"Redis GET异常: {key}, {e}")
            return None
    
    def set(self, key, value, expire=None):
        """
        设置键值
        
        参数:
        - key: 键名
        - value: 键值
        - expire: 过期时间（秒），如果为None则不设置过期时间
        
        返回:
        - 成功返回True，失败返回False
        """
        try:
            result = self.redis.set(key, value, ex=expire)
            logger.debug(f"Redis SET: {key} = {value}, expire={expire}, result={result}")
            return result
        except Exception as e:
            logger.error(f"Redis SET异常: {key}, {value}, {e}")
            return False
    
    def delete(self, key):
        """
        删除键
        
        参数:
        - key: 键名
        
        返回:
        - 成功返回True，失败返回False
        """
        try:
            result = self.redis.delete(key)
            logger.debug(f"Redis DELETE: {key}, result={result}")
            return result > 0
        except Exception as e:
            logger.error(f"Redis DELETE异常: {key}, {e}")
            return False
    
    def exists(self, key):
        """
        检查键是否存在
        
        参数:
        - key: 键名
        
        返回:
        - 存在返回True，不存在返回False
        """
        try:
            result = self.redis.exists(key)
            logger.debug(f"Redis EXISTS: {key}, result={result}")
            return result > 0
        except Exception as e:
            logger.error(f"Redis EXISTS异常: {key}, {e}")
            return False
    
    def wait_for_key(self, key, timeout=60, interval=1):
        """
        等待键出现
        
        参数:
        - key: 键名
        - timeout: 超时时间（秒）
        - interval: 检查间隔（秒）
        
        返回:
        - 键值，如果超时则返回None
        """
        start_time = time.time()
        while time.time() - start_time < timeout:
            if self.exists(key):
                return self.get(key)
            time.sleep(interval)
        logger.warning(f"等待键超时: {key}, timeout={timeout}")
        return None
