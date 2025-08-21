"""
Token存储工具，用于在进程间共享Token信息
"""

import os
import json
import logging
import threading
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("token_storage.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Token存储文件路径
TOKEN_FILE = "user_tokens.json"

class TokenStorage:
    """Token存储类，用于在进程间共享Token信息"""
    
    _instance = None
    _lock = threading.RLock()
    
    def __new__(cls):
        """单例模式"""
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(TokenStorage, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance
    
    def __init__(self):
        """初始化"""
        if self._initialized:
            return
        
        with self._lock:
            self._initialized = True
            self.tokens = {}
            self.load_tokens()
    
    def load_tokens(self):
        """从文件加载Token信息"""
        try:
            if os.path.exists(TOKEN_FILE):
                with open(TOKEN_FILE, 'r', encoding='utf-8') as f:
                    self.tokens = json.load(f)
                logger.info(f"从文件加载了 {len(self.tokens)} 个Token")
            else:
                logger.warning(f"Token文件 {TOKEN_FILE} 不存在")
        except Exception as e:
            logger.error(f"加载Token文件失败: {e}")
    
    def save_tokens(self):
        """保存Token信息到文件"""
        try:
            with open(TOKEN_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.tokens, f, indent=2)
            logger.info(f"保存了 {len(self.tokens)} 个Token到文件")
        except Exception as e:
            logger.error(f"保存Token文件失败: {e}")
    
    def add_token(self, user_id, token_info):
        """添加Token信息"""
        with self._lock:
            self.tokens[str(user_id)] = token_info
            self.save_tokens()
    
    def get_token(self, user_id=None):
        """获取Token信息"""
        with self._lock:
            # 重新加载，确保获取最新的Token
            self.load_tokens()
            
            if user_id:
                return self.tokens.get(str(user_id))
            else:
                # 如果没有指定用户ID，返回第一个可用的Token
                if self.tokens:
                    return list(self.tokens.values())[0]
                else:
                    logger.warning("Token字典为空")
                    return None
    
    def get_all_tokens(self):
        """获取所有Token信息"""
        with self._lock:
            # 重新加载，确保获取最新的Token
            self.load_tokens()
            return self.tokens
    
    def refresh_token(self, user_id, token_info):
        """刷新Token信息"""
        with self._lock:
            self.tokens[str(user_id)] = token_info
            self.save_tokens()
    
    def remove_token(self, user_id):
        """删除Token信息"""
        with self._lock:
            if str(user_id) in self.tokens:
                del self.tokens[str(user_id)]
                self.save_tokens()
    
    def clear_tokens(self):
        """清空所有Token信息"""
        with self._lock:
            self.tokens = {}
            self.save_tokens()
    
    def get_token_count(self):
        """获取Token数量"""
        with self._lock:
            return len(self.tokens)

# 全局实例
token_storage = TokenStorage()
