"""
数据库连接工具
"""

import logging
import pymysql
from typing import List, Dict, Any, Optional

# 配置日志
logger = logging.getLogger(__name__)

class DatabaseConnection:
    """MySQL数据库连接类"""
    
    def __init__(self, host: str, port: int, database: str, user: str, password: str):
        """
        初始化数据库连接
        
        参数:
        - host: 数据库主机地址
        - port: 数据库端口
        - database: 数据库名
        - user: 用户名
        - password: 密码
        """
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.connection = None
        self.cursor = None
    
    def connect(self) -> bool:
        """
        连接数据库
        
        返回:
        - 是否连接成功
        """
        try:
            self.connection = pymysql.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password,
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor
            )
            self.cursor = self.connection.cursor()
            logger.info(f"数据库连接成功: {self.host}:{self.port}/{self.database}")
            return True
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            return False
    
    def close(self) -> None:
        """关闭数据库连接"""
        try:
            if self.cursor:
                self.cursor.close()
            if self.connection:
                self.connection.close()
            logger.info("数据库连接已关闭")
        except Exception as e:
            logger.error(f"关闭数据库连接失败: {e}")
    
    def execute_query(self, query: str) -> bool:
        """
        执行SQL查询（INSERT, UPDATE, DELETE等）
        
        参数:
        - query: SQL查询语句
        
        返回:
        - 是否执行成功
        """
        try:
            if not self.connection or not self.cursor:
                logger.error("数据库未连接")
                return False
            
            self.cursor.execute(query)
            self.connection.commit()
            logger.info(f"SQL执行成功: {query}")
            return True
        except Exception as e:
            logger.error(f"SQL执行失败: {query}, 错误: {e}")
            if self.connection:
                self.connection.rollback()
            return False
    
    def fetch_data(self, query: str) -> List[Dict[str, Any]]:
        """
        执行SELECT查询并获取结果
        
        参数:
        - query: SQL查询语句
        
        返回:
        - 查询结果列表
        """
        try:
            if not self.connection or not self.cursor:
                logger.error("数据库未连接")
                return []
            
            self.cursor.execute(query)
            result = self.cursor.fetchall()
            logger.info(f"查询成功: {query}")
            return result
        except Exception as e:
            logger.error(f"查询失败: {query}, 错误: {e}")
            return []
