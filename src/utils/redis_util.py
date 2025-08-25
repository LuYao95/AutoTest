"""
Redis工具类
"""

import redis
import logging

# 配置日志
logger = logging.getLogger(__name__)

class RedisHelper:
    """Redis工具类"""
    
    def __init__(self, host='192.168.110.81', port=16379, password='biya1234', db=15, decode_responses=True):
        """
        初始化 RedisHelper 对象
        
        参数:
        - host: Redis服务地址，默认'192.168.110.81'
        - port: Redis服务端口，默认16379
        - password: Redis密码，默认'biya1234'
        - db: 默认连接的数据库索引，默认15
        - decode_responses: 是否解码返回的值为字符串，默认True
        """
        try:
            self.redis_client = redis.Redis(
                host=host,
                port=port,
                password=password,
                db=db,
                decode_responses=decode_responses
            )
            # 测试连接
            if self.redis_client.ping():
                logger.info("成功连接到Redis")
        except Exception as e:
            logger.error(f"无法连接到Redis: {e}")
            raise ConnectionError(f"无法连接到Redis: {e}")
    
    def set_key(self, key, value, ex=None):
        """
        设置键值对
        
        参数:
        - key: 键
        - value: 值
        - ex: 过期时间（秒），默认None
        
        返回:
        - True/False
        """
        try:
            return self.redis_client.set(key, value, ex=ex)
        except Exception as e:
            logger.error(f"设置键值失败: {e}")
            return False
    
    def get_key(self, key):
        """
        获取指定键的值
        
        参数:
        - key: 键
        
        返回:
        - 值或None
        """
        try:
            return self.redis_client.get(key)
        except Exception as e:
            logger.error(f"获取键值失败: {e}")
            return None
    
    def delete_key(self, key):
        """
        删除指定键
        
        参数:
        - key: 键
        
        返回:
        - 删除的键数量
        """
        try:
            return self.redis_client.delete(key)
        except Exception as e:
            logger.error(f"删除键失败: {e}")
            return 0
    
    def get_all_keys(self, pattern='*'):
        """
        获取所有符合模式的键
        
        参数:
        - pattern: 键模式，默认'*'
        
        返回:
        - 键列表
        """
        try:
            return self.redis_client.keys(pattern)
        except Exception as e:
            logger.error(f"获取键失败: {e}")
            return []
    
    def switch_db(self, db_index):
        """
        切换数据库
        
        参数:
        - db_index: 数据库索引
        """
        try:
            self.redis_client.select(db_index)
            logger.info(f"已切换到数据库 {db_index}")
        except Exception as e:
            logger.error(f"切换数据库失败: {e}")
    
    def close(self):
        """关闭连接"""
        try:
            self.redis_client.close()
            logger.info("Redis连接已关闭")
        except Exception as e:
            logger.error(f"关闭连接失败: {e}")
