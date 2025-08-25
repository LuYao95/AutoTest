"""
登录工具
"""

import secrets
import string
import logging
import json
from typing import Dict, Any, Optional

# 配置日志
logger = logging.getLogger(__name__)

class LoginUser:
    """登录用户类"""
    
    def __init__(self, base_url=None, headers=None):
        """
        初始化登录用户
        
        参数:
        - base_url: API基础URL
        - headers: 请求头
        """
        self.base_url = base_url
        self.headers = headers or {}
    
    def get_token(self, email, pwd):
        """
        获取用户Token
        
        参数:
        - email: 用户邮箱
        - pwd: 用户密码
        
        返回:
        - Token信息字典或None
        """
        try:
            # 导入必要的模块
            from httpUtil2 import HttpRequests
            from optiontest import encryption_parameter_for_go
            from redisUtil import RedisHelper
            
            # 创建一个新的请求实例，确保不会影响全局headers
            http_requests = HttpRequests(
                base_url=self.base_url,
                headers=self.headers.copy()  # 使用headers的副本而不是引用
            )
            
            # 第一步：请求验证码
            json_data = {"email": email}
            encrypted_parameters = encryption_parameter_for_go(json_data)
            logger.debug(f"加密前参数：{json_data}")
            logger.debug(f"加密后参数：{encrypted_parameters}")
            
            response = http_requests.post('/api/nt/v1/login/code?lang=zh-cn&language=zh-cn', json=encrypted_parameters)
            if response:
                logger.debug(f"验证码请求响应：{response.text}")
                value = ""
                
                # 从Redis获取验证码
                try:
                    redis_tool = RedisHelper()
                    redis_tool.switch_db(15)  # 切换到Redis数据库15
                    
                    # 尝试获取验证码，最多等待30秒
                    for _ in range(30):
                        value = redis_tool.get_key(email + '_wallet_login')
                        if value:
                            logger.info(f"获取到验证码：{value}")
                            break
                        import time
                        time.sleep(1)
                    
                    if not value:
                        logger.error("获取验证码超时")
                        return None
                except Exception as e:
                    logger.error(f"从Redis获取验证码失败：{e}")
                    return None
                
                # 第二步：使用验证码登录
                json_data = {"password": pwd, "email": email, "code": value}
                encrypted_parameters = encryption_parameter_for_go(json_data)
                
                # 创建新的headers字典，确保它不包含任何认证信息
                clean_headers = self.headers.copy()
                # 确保没有认证信息
                if 'Authorization' in clean_headers:
                    clean_headers.pop('Authorization')
                if 'refresh-token' in clean_headers:
                    clean_headers.pop('refresh-token')
                
                # 使用干净的headers创建新的请求实例
                login_requests = HttpRequests(
                    base_url=self.base_url,
                    headers=clean_headers
                )
                
                # 使用新的请求实例发送登录请求
                response = login_requests.post('/api/nt/v1/login/emailV2?lang=zh-cn&language=zh-cn', json=encrypted_parameters)
                if response:
                    logger.debug(f"登录响应：{response.text}")
                    data = response.json()
                    
                    # 检查登录是否成功
                    if data.get("code") != 200:
                        logger.error(f"登录失败：{data}")
                        return None
                    
                    # 检查必要字段是否存在
                    if not data.get("data", {}).get("access_token"):
                        logger.error(f"登录响应中缺少access_token：{data}")
                        return None
                    
                    # 创建返回的token信息字典
                    token_info = {}
                    
                    if str(data["data"]["access_token"]).strip():
                        token_info["Authorization"] = "Bearer " + data["data"]["access_token"]
                    
                    if str(data["data"].get("refresh_token", "")).strip():
                        token_info["refresh_token"] = data["data"]["refresh_token"]
                    else:
                        logger.warning("登录响应中没有refresh_token，使用默认值")
                        token_info["refresh_token"] = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3NTUzNDM0OTcsImlhdCI6MTc1Mjc1MTQ5NywianRpIjoiZGUwZWQ4NDUtM2M4YS00Yjk3LWFlMTctZGZlZTgxZTgwODc1In0.ZZvkf_hXfLddKrtttpjiDH0uJa9XO9EgT2IDEWSuVoI"
                    
                    if str(data["data"].get("device_id", "")).strip():
                        token_info["device_id"] = str(data["data"]["device_id"])
                    else:
                        logger.warning("登录响应中没有device_id，使用默认值")
                        token_info["device_id"] = "1074735451"
                    
                    # 生成随机设备UUID
                    device_uuid = self._generate_secure_device_uuid()
                    
                    # 添加设备UUID到token信息
                    token_info["device_uuid"] = device_uuid
                    
                    logger.info(f"登录成功，获取到Token信息")
                    
                    # 返回token信息
                    return token_info
            
            logger.error("请求验证码失败")
            return None
        except Exception as e:
            logger.error(f"登录异常：{e}")
            return None
    
    def _generate_secure_device_uuid(self, length=32):
        """
        生成安全的设备UUID
        
        参数:
        - length: UUID长度
        
        返回:
        - UUID字符串
        """
        # 定义字符集，包括大小写字母和数字
        characters = string.ascii_letters + string.digits
        # 使用secrets.choice从字符集中随机选择字符
        device_uuid = ''.join(secrets.choice(characters) for _ in range(length))
        return device_uuid
