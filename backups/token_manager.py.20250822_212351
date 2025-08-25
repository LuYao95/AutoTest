# -*- coding: utf-8 -*-
"""
Token管理工具，负责登录、token刷新和token有效性检查
"""

import os
import json
import time
import logging
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)
import threading
from datetime import datetime
from typing import Dict, Any, Optional, List, Tuple
import base64  # 用于解析JWT
import requests  # 用于直接调用API

# 导入环境配置
from src.config.env_config import get_api_url, get_api_host, get_db_config

# 配置日志
logger = logging.getLogger(__name__)

class TokenManager:
    """Token管理类，负责登录、token刷新和token有效性检查"""
    
    _instance = None
    _lock = threading.RLock()
    
    def __new__(cls):
        """单例模式"""
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(TokenManager, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance
    
    def update_user_passport_status(self, email, is_passport):
        """更新用户护照状态
        
        参数:
        - email: 用户邮箱
        - is_passport: 设置为True表示通过护照验证，False表示未通过
        """
        try:
            # 导入数据库连接模块
            from src.utils.db_connector import DatabaseConnection
            
            # 获取数据库配置
            db_config = get_db_config('mysql')
            
            # 连接数据库
            with DatabaseConnection(
                host=db_config.get('host'),
                port=db_config.get('port'),
                database=db_config.get('database'),
                user=db_config.get('user'),
                password=db_config.get('password')
            ) as conn:
                # 更新用户护照状态
                sql = "UPDATE biya_user_config SET is_passport = %s WHERE email = %s"
                params = (1 if is_passport else 0, email)
                conn.execute(sql, params)
                logger.info(f"更新用户护照状态成功: email={email}, is_passport={is_passport}")
        except Exception as e:
            logger.error(f"更新用户护照状态失败: {e}")
    
    def __init__(self):
        """初始化"""
        if self._initialized:
            return
        
        # 导入token存储模块
        from src.utils.token_storage import TokenStorage
        
        # 初始化token存储
        self.token_storage = TokenStorage()
        
        # 初始化登录用户模块
        from src.utils.login_util import LoginUser
        self.login_user = LoginUser()
        
        # 启动token检查线程
        self._start_token_check_thread()
        
        self._initialized = True
    
    def login_user(self, email, password, mode="OC"):
        """
        登录用户并获取token
        
        参数:
        - email: 用户邮箱
        - password: 用户密码
        - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)
        
        返回:
        - 成功返回True，失败返回False
        """
        try:
            # 更新用户护照状态为未通过
            self.update_user_passport_status(email, False)
            
            # 创建新的LoginUser实例，确保每次登录使用干净的headers
            from src.utils.login_util import LoginUser
            login_user = LoginUser()
            
            # 设置正确的host头
            login_user.http_requests.headers["host"] = get_api_host('user')
            
            # 获取token
            user_info = login_user.get_token(email, password)
            
            if user_info:
                # 添加到token存储
                self.token_storage.add_token(email, user_info, mode)
                
                # 更新用户护照状态为已通过
                self.update_user_passport_status(email, True)
                
                logger.info(f"用户登录成功: {email}, mode={mode}")
                return True
            else:
                logger.error(f"用户登录失败: {email}, mode={mode}")
                return False
        except Exception as e:
            logger.error(f"用户登录异常: {email}, mode={mode}, error={e}")
            return False
    
    def refresh_token(self, email, mode="OC"):
        """
        刷新用户token
        
        参数:
        - email: 用户邮箱
        - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)
        
        返回:
        - 成功返回True，失败返回False
        """
        try:
            # 获取用户token信息
            user_info = self.token_storage.get_token(email, mode)
            if not user_info:
                logger.warning(f"用户没有Token信息: {email}, mode={mode}")
                return False
            
            # 构建请求头
            headers = {
                'Content-Type': 'application/json; charset=UTF-8',
                'Accept': '*/*',
                'AppVersionName': '2.8.700',
                'Authorization': user_info.get('Authorization', ''),
                'byplatform': 'android',
                'device-id': user_info.get('device_id', ''),
                'device-uuid': user_info.get('device_uuid', ''),
                'host': get_api_host('user'),  # 使用环境配置中的host
                'Machine': 'samsung-SM-S9010,14,o',
                'refresh-token': user_info.get('refresh-token', ''),
                'sign': user_info.get('sign', ''),
                'timestamp': str(int(time.time() * 1000)),
                'User-Agent': 'android(14)'
            }
            
            # 构建请求URL
            url = get_api_url('user', 'token_refresh', query_params={
                'lang': 'zh-cn',
                'language': 'zh-cn'
            })
            
            logger.debug(f"刷新token请求URL: {url}")
            
            # 发送请求
            response = requests.post(url, headers=headers, json={})
            
            # 检查响应状态码
            if response.status_code == 200:
                result = response.json()
                if result.get('code') == 200 and result.get('data'):
                    # 更新token信息
                    user_info['Authorization'] = f"Bearer {result['data']['token']}"
                    user_info['refresh-token'] = result['data']['refreshToken']
                    
                    # 更新token存储
                    self.token_storage.refresh_token(email, user_info, mode)
                    
                    logger.info(f"刷新token成功: {email}, mode={mode}")
                    return True
                else:
                    logger.error(f"刷新token失败: {email}, mode={mode}, result={result}")
                    
                    # 尝试重新登录
                    if user_info.get('password'):
                        logger.info(f"尝试重新登录: {email}, mode={mode}")
                        return self.login_user(email, user_info['password'], mode)
                    return False
            else:
                logger.error(f"刷新token请求失败: {email}, mode={mode}, status_code={response.status_code}, response={response.text}")
                
                # 尝试重新登录
                if user_info.get('password'):
                    logger.info(f"尝试重新登录: {email}, mode={mode}")
                    return self.login_user(email, user_info['password'], mode)
                return False
        except Exception as e:
            logger.error(f"刷新token异常: {email}, mode={mode}, error={e}")
            return False
    
    def check_and_refresh_token_if_needed(self, email, mode="OC"):
        """
        检查并在需要时刷新token
        
        参数:
        - email: 用户邮箱
        - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)
        
        返回:
        - 成功返回用户信息，失败返回None
        """
        try:
            # 获取用户token信息
            user_info = self.token_storage.get_token(email, mode)
            if not user_info:
                logger.warning(f"用户没有Token信息: {email}, mode={mode}")
                return None
            
            # 检查token是否过期
            if 'Authorization' in user_info and user_info['Authorization'].startswith('Bearer '):
                token = user_info['Authorization'].split(' ')[1]
                
                # 解析JWT token
                try:
                    # JWT token由三部分组成，用.分隔，第二部分是payload
                    payload = token.split('.')[1]
                    # 添加padding
                    payload += '=' * (4 - len(payload) % 4)
                    # 解码
                    decoded = json.loads(base64.b64decode(payload).decode('utf-8'))
                    
                    # 检查过期时间
                    if 'exp' in decoded:
                        exp_time = decoded['exp']
                        now = time.time()
                        
                        # 如果token将在30分钟内过期，则刷新
                        if exp_time - now < 1800:  # 30分钟 = 1800秒
                            logger.info(f"Token即将过期，刷新token: {email}, mode={mode}, exp_time={datetime.fromtimestamp(exp_time)}")
                            if self.refresh_token(email, mode):
                                # 重新获取用户信息
                                user_info = self.token_storage.get_token(email, mode)
                except Exception as e:
                    logger.error(f"解析JWT token异常: {email}, mode={mode}, error={e}")
                    # 尝试刷新token
                    if self.refresh_token(email, mode):
                        # 重新获取用户信息
                        user_info = self.token_storage.get_token(email, mode)
            
            return user_info
        except Exception as e:
            logger.error(f"检查并刷新token异常: {email}, mode={mode}, error={e}")
            return None
    
    def batch_login_users(self, oc_credentials_file="oc_user_credentials.json", bs_credentials_file="bs_user_credentials.json"):
        """
        批量登录用户
        
        参数:
        - oc_credentials_file: 开平仓模式用户凭证文件路径
        - bs_credentials_file: 买卖模式用户凭证文件路径
        
        返回:
        - (oc_success_count, bs_success_count): 成功登录的开平仓模式和买卖模式用户数量
        """
        # 清空token存储
        self.token_storage.clear_tokens()
        
        # 加载开平仓模式用户凭证
        oc_users = []
        if os.path.exists(oc_credentials_file):
            try:
                with open(oc_credentials_file, 'r', encoding='utf-8') as f:
                    oc_users = json.load(f)
            except Exception as e:
                logger.error(f"加载开平仓模式用户凭证文件失败: {e}")
        
        # 加载买卖模式用户凭证
        bs_users = []
        if os.path.exists(bs_credentials_file):
            try:
                with open(bs_credentials_file, 'r', encoding='utf-8') as f:
                    bs_users = json.load(f)
            except Exception as e:
                logger.error(f"加载买卖模式用户凭证文件失败: {e}")
        
        # 批量登录开平仓模式用户
        oc_success_count = 0
        for user in oc_users:
            if self.login_user(user['email'], user['password'], "OC"):
                oc_success_count += 1
        
        # 批量登录买卖模式用户
        bs_success_count = 0
        for user in bs_users:
            if self.login_user(user['email'], user['password'], "BS"):
                bs_success_count += 1
        
        logger.info(f"批量登录完成，共登录 {oc_success_count + bs_success_count} 个用户 (开平仓: {oc_success_count}, 买卖: {bs_success_count})")
        return oc_success_count, bs_success_count
    
    def _start_token_check_thread(self):
        """启动token检查线程"""
        def check_tokens():
            while True:
                try:
                    self._check_all_tokens()
                except Exception as e:
                    logger.error(f"检查token异常: {e}")
                
                # 每30分钟检查一次
                time.sleep(1800)
        
        # 创建并启动线程
        thread = threading.Thread(target=check_tokens, daemon=True)
        thread.start()
        logger.info("Token检查线程已启动")
    
    def _check_all_tokens(self):
        """检查所有token"""
        # 检查开平仓模式token
        self._check_mode_tokens("OC")
        
        # 检查买卖模式token
        self._check_mode_tokens("BS")
    
    def _check_mode_tokens(self, mode):
        """
        检查指定模式的所有token
        
        参数:
        - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)
        """
        # 获取所有token
        tokens = self.token_storage.get_all_tokens(mode)
        if not tokens:
            logger.warning(f"{mode}模式Token字典为空")
            return
        
        # 检查每个token
        for email, user_info in tokens.items():
            try:
                # 检查token是否过期
                if 'Authorization' in user_info and user_info['Authorization'].startswith('Bearer '):
                    token = user_info['Authorization'].split(' ')[1]
                    
                    # 解析JWT token
                    try:
                        # JWT token由三部分组成，用.分隔，第二部分是payload
                        payload = token.split('.')[1]
                        # 添加padding
                        payload += '=' * (4 - len(payload) % 4)
                        # 解码
                        decoded = json.loads(base64.b64decode(payload).decode('utf-8'))
                        
                        # 检查过期时间
                        if 'exp' in decoded:
                            exp_time = decoded['exp']
                            now = time.time()
                            
                            # 如果token将在30分钟内过期，则刷新
                            if exp_time - now < 1800:  # 30分钟 = 1800秒
                                logger.info(f"Token即将过期，刷新token: {email}, mode={mode}, exp_time={datetime.fromtimestamp(exp_time)}")
                                self.refresh_token(email, mode)
                    except Exception as e:
                        logger.error(f"解析JWT token异常: {email}, mode={mode}, error={e}")
                        # 尝试刷新token
                        self.refresh_token(email, mode)
            except Exception as e:
                logger.error(f"检查token异常: {email}, mode={mode}, error={e}")

# 创建单例实例
token_manager = TokenManager()
