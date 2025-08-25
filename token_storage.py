"""
Token存储工具，用于在进程间共享Token信息
"""

import os
import json
import logging
import threading
from datetime import datetime

# 配置日志
# 使用统一日志配置
from src.utils.direct_logger import get_module_logger

# 获取日志记录器
logger = get_module_logger("token_storage")

# Token存储文件路径
OC_TOKEN_FILE = "oc_user_tokens.json"
BS_TOKEN_FILE = "bs_user_tokens.json"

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
            self.oc_tokens = {}  # 开平仓模式用户token
            self.bs_tokens = {}  # 买卖模式用户token
            self.load_tokens()
    
    def load_tokens(self):
        """从文件加载Token信息"""
        # 加载开平仓模式用户token
        try:
            if os.path.exists(OC_TOKEN_FILE):
                with open(OC_TOKEN_FILE, 'r', encoding='utf-8') as f:
                    self.oc_tokens = json.load(f)
                logger.info(f"从文件加载了 {len(self.oc_tokens)} 个开平仓模式用户Token")
            else:
                logger.warning(f"开平仓模式Token文件 {OC_TOKEN_FILE} 不存在")
        except Exception as e:
            logger.error(f"加载开平仓模式Token文件失败: {e}")
        
        # 加载买卖模式用户token
        try:
            if os.path.exists(BS_TOKEN_FILE):
                with open(BS_TOKEN_FILE, 'r', encoding='utf-8') as f:
                    self.bs_tokens = json.load(f)
                logger.info(f"从文件加载了 {len(self.bs_tokens)} 个买卖模式用户Token")
            else:
                logger.warning(f"买卖模式Token文件 {BS_TOKEN_FILE} 不存在")
        except Exception as e:
            logger.error(f"加载买卖模式Token文件失败: {e}")
    
    def save_oc_tokens(self):
        """保存开平仓模式Token信息到文件"""
        try:
            with open(OC_TOKEN_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.oc_tokens, f, indent=2)
            logger.info(f"保存了 {len(self.oc_tokens)} 个开平仓模式Token到文件")
        except Exception as e:
            logger.error(f"保存开平仓模式Token文件失败: {e}")
    
    def save_bs_tokens(self):
        """保存买卖模式Token信息到文件"""
        try:
            with open(BS_TOKEN_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.bs_tokens, f, indent=2)
            logger.info(f"保存了 {len(self.bs_tokens)} 个买卖模式Token到文件")
        except Exception as e:
            logger.error(f"保存买卖模式Token文件失败: {e}")
    
    def add_token(self, user_id, token_info, mode="OC"):
        """
        添加Token信息
        
        参数:
        - user_id: 用户ID
        - token_info: Token信息
        - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)
        """
        with self._lock:
            if mode == "OC":
                self.oc_tokens[str(user_id)] = token_info
                self.save_oc_tokens()
            elif mode == "BS":
                self.bs_tokens[str(user_id)] = token_info
                self.save_bs_tokens()
            else:
                logger.error(f"不支持的交易模式: {mode}")
    
    def get_token(self, user_id=None, mode="OC"):
        """
        获取Token信息
        
        参数:
        - user_id: 用户ID，如果为None则返回第一个可用的Token
        - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)
        
        返回:
        - Token信息或None
        """
        with self._lock:
            # 重新加载，确保获取最新的Token
            self.load_tokens()
            
            tokens_dict = self.oc_tokens if mode == "OC" else self.bs_tokens
            
            if user_id:
                return tokens_dict.get(str(user_id))
            else:
                # 如果没有指定用户ID，返回第一个可用的Token
                if tokens_dict:
                    return list(tokens_dict.values())[0]
                else:
                    logger.warning(f"{mode}模式Token字典为空")
                    return None
    
    def get_all_tokens(self, mode="OC"):
        """
        获取所有Token信息
        
        参数:
        - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)
        
        返回:
        - Token字典
        """
        with self._lock:
            # 重新加载，确保获取最新的Token
            self.load_tokens()
            return self.oc_tokens if mode == "OC" else self.bs_tokens
    
    def refresh_token(self, user_id, token_info, mode="OC"):
        """
        刷新Token信息
        
        参数:
        - user_id: 用户ID
        - token_info: Token信息
        - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)
        """
        with self._lock:
            if mode == "OC":
                self.oc_tokens[str(user_id)] = token_info
                self.save_oc_tokens()
            elif mode == "BS":
                self.bs_tokens[str(user_id)] = token_info
                self.save_bs_tokens()
            else:
                logger.error(f"不支持的交易模式: {mode}")
    
    def remove_token(self, user_id, mode="OC"):
        """
        删除Token信息
        
        参数:
        - user_id: 用户ID
        - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)
        """
        with self._lock:
            if mode == "OC":
                if str(user_id) in self.oc_tokens:
                    del self.oc_tokens[str(user_id)]
                    self.save_oc_tokens()
            elif mode == "BS":
                if str(user_id) in self.bs_tokens:
                    del self.bs_tokens[str(user_id)]
                    self.save_bs_tokens()
            else:
                logger.error(f"不支持的交易模式: {mode}")
    
    def clear_tokens(self, mode=None):
        """
        清空Token信息
        
        参数:
        - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)，如果为None则清空所有
        """
        with self._lock:
            if mode is None or mode == "OC":
                self.oc_tokens = {}
                self.save_oc_tokens()
            
            if mode is None or mode == "BS":
                self.bs_tokens = {}
                self.save_bs_tokens()
    
    def get_token_count(self, mode=None):
        """
        获取Token数量
        
        参数:
        - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)，如果为None则返回总数
        
        返回:
        - Token数量
        """
        with self._lock:
            if mode == "OC":
                return len(self.oc_tokens)
            elif mode == "BS":
                return len(self.bs_tokens)
            else:
                return len(self.oc_tokens) + len(self.bs_tokens)

# 全局实例
token_storage = TokenStorage()
