import redis

class RedisHelper:
    def __init__(self, host='192.168.110.81', port=16379, password='biya1234', db=15, decode_responses=True):
        """
        初始化 RedisHelper 对象。
        :param host: Redis 服务地址，默认 'localhost'
        :param port: Redis 服务端口，默认 6379
        :param password: Redis 密码，默认 None
        :param db: 默认连接的数据库索引，默认 0
        :param decode_responses: 是否解码返回的值为字符串，默认 True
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
                print("成功连接到 Redis")
        except Exception as e:
            raise ConnectionError(f"无法连接到 Redis: {e}")

    def set_key(self, key, value, ex=None):
        """
        设置键值对
        :param key: 键
        :param value: 值
        :param ex: 过期时间（秒），默认 None
        :return: True/False
        """
        try:
            return self.redis_client.set(key, value, ex=ex)
        except Exception as e:
            print(f"设置键值失败: {e}")
            return False

    def get_key(self, key):
        """
        获取指定键的值
        :param key: 键
        :return: 值或 None
        """
        try:
            return self.redis_client.get(key)
        except Exception as e:
            print(f"获取键值失败: {e}")
            return None

    def delete_key(self, key):
        """
        删除指定键
        :param key: 键
        :return: 删除的键数量
        """
        try:
            return self.redis_client.delete(key)
        except Exception as e:
            print(f"删除键失败: {e}")
            return 0

    def get_all_keys(self, pattern='*'):
        """
        获取所有符合模式的键
        :param pattern: 键模式，默认 '*'
        :return: 键列表
        """
        try:
            return self.redis_client.keys(pattern)
        except Exception as e:
            print(f"获取键失败: {e}")
            return []

    def switch_db(self, db_index):
        """
        切换数据库
        :param db_index: 数据库索引
        """
        try:
            self.redis_client.select(db_index)
            print(f"已切换到数据库 {db_index}")
        except Exception as e:
            print(f"切换数据库失败: {e}")

    def close(self):
        """
        关闭连接
        """
        try:
            self.redis_client.close()
            print("Redis 连接已关闭")
        except Exception as e:
            print(f"关闭连接失败: {e}")
