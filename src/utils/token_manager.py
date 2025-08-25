"""
Token管理工具，负责登录、token刷新和token有效性检查
"""

import os
import json
import time
import logging
import threading
from datetime import datetime
from typing import Dict, Any, Optional, List
import base64  # 用于解析JWT
import requests  # 用于直接调用API

# 配置日志
logger = logging.getLogger(__name__)

class TokenManager:
    """Token管理类，负责登录、token刷新和token有效性检查"""
    
    _instance = None
    _lock = threading.RLock()
    
    # 数据库配置
    DB_CONFIG = {
        "host": "192.168.110.81",
        "port": 13306,
        "database": "wallet_depot",
        "user": "root",
        "password": "biya1234"
    }
    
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
            
            # 创建数据库连接
            db = DatabaseConnection(
                host=self.DB_CONFIG["host"],
                port=self.DB_CONFIG["port"],
                database=self.DB_CONFIG["database"],
                user=self.DB_CONFIG["user"],
                password=self.DB_CONFIG["password"]
            )
            
            # 连接数据库
            db.connect()
            
            # 查询用户ID
            select_query = f"SELECT * FROM biya_user WHERE email = '{email.lower()}'"
            results = db.fetch_data(select_query)
            
            if results:
                user_id = results[0][0]
                # 更新护照状态
                update_query = f"UPDATE biya_user_config SET is_passport = {1 if is_passport else 0} WHERE user_id = {user_id}"
                db.execute_query(update_query)
                logger.info(f"用户 {email} 护照状态已更新为: {is_passport}")
            else:
                logger.warning(f"未找到用户: {email}")
        except Exception as e:
            logger.error(f"更新用户护照状态失败: {e}")
        finally:
            # 关闭数据库连接
            if 'db' in locals() and db:
                db.close()
    
    def __init__(self):
        """初始化"""
        if self._initialized:
            return
        
        with self._lock:
            self._initialized = True
            # 导入LoginUser类
            from src.utils.login_util import LoginUser
            
            # 确保登录时使用正确的host
            self.login_util = LoginUser(
                base_url='http://192.168.110.81:9080',
                headers={
                    'User-Agent': 'android(14)',
                    'Content-Type': 'application/json',
                    'Accept': '*/*',
                    'device-uuid': "249e9532972bc3d84865ed6b4b1859123",
                    'Connection': 'keep-alive',
                    'Accept-Language': 'zh-Hans;q=1',
                    'byplatform': 'android',
                    'device-id': '',
                    'AppVersionName': '2.8.600',
                    'Machine': 'samsung-SM-S9010,14,o',
                    'host': 'dev.gapi-user.biya.in',  # 登录接口使用用户服务host
                    'Authorization': ''
                }
            )
            # 启动token检查线程
            self._start_token_check_thread()
    
    def login_user(self, email: str, password: str, mode: str = "OC") -> Dict[str, Any]:
        """
        登录用户
        
        参数:
        - email: 用户邮箱
        - password: 用户密码
        - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)
        
        返回:
        - token信息字典
        """
        try:
            # 导入必要的模块
            from src.utils.login_util import LoginUser
            from src.utils.token_storage import token_storage
            
            logger.info(f"开始登录用户: {email}")
            
            # 登录前将is_passport设置为0
            try:
                self.update_user_passport_status(email, False)
                logger.info(f"用户 {email} 登录前将is_passport设置为0")
            except Exception as e:
                logger.error(f"更新用户护照状态失败: {e}")
            
            # 为每个用户创建新的LoginUser实例，确保使用干净的headers
            login_util = LoginUser(
                base_url='http://192.168.110.81:9080',
                headers={
                    'User-Agent': 'android(14)',
                    'Content-Type': 'application/json',
                    'Accept': '*/*',
                    'device-uuid': "249e9532972bc3d84865ed6b4b1859123",
                    'Connection': 'keep-alive',
                    'Accept-Language': 'zh-Hans;q=1',
                    'byplatform': 'android',
                    'device-id': '',
                    'AppVersionName': '2.8.600',
                    'Machine': 'samsung-SM-S9010,14,o',
                    'host': 'dev.gapi-user.biya.in',  # 登录接口使用用户服务host
                    'Authorization': ''
                }
            )
            
            token_info = login_util.get_token(email=email, pwd=password)
            
            if token_info:
                # 解析JWT token获取exp和id
                import base64
                import json
                
                # 解析Authorization token
                auth_token = token_info.get('Authorization', '')
                if auth_token.startswith('Bearer '):
                    auth_token = auth_token[7:]  # 移除"Bearer "前缀
                
                # 解析JWT的第二部分(payload)
                try:
                    payload = auth_token.split('.')[1]
                    # 添加必要的padding
                    payload += '=' * ((4 - len(payload) % 4) % 4)
                    decoded_payload = base64.b64decode(payload).decode('utf-8')
                    token_data = json.loads(decoded_payload)
                    
                    # 获取过期时间和用户ID
                    exp_time = token_data.get('exp', 0)
                    user_id = token_data.get('id', 0)
                    
                    # 添加到token信息中
                    token_info['exp'] = exp_time
                    token_info['id'] = user_id
                    
                    logger.info(f"用户 {email} (ID: {user_id}) 登录成功，token过期时间: {datetime.fromtimestamp(exp_time)}")
                    
                    # 登录成功后将is_passport设置为1
                    try:
                        self.update_user_passport_status(email, True)
                        logger.info(f"用户 {email} 登录成功后将is_passport设置为1")
                    except Exception as e:
                        logger.error(f"更新用户护照状态失败: {e}")
                    
                    # 保存到token存储，根据模式选择存储位置
                    token_storage.add_token(user_id, token_info, mode)
                    return token_info
                except Exception as e:
                    logger.error(f"解析token失败: {e}")
            
            logger.error(f"用户 {email} 登录失败")
            return None
        except Exception as e:
            logger.error(f"登录异常: {e}")
            return None
    
    def refresh_token(self, user_id: str, token_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        刷新token
        
        参数:
        - user_id: 用户ID
        - token_info: 当前token信息
        
        返回:
        - 新的token信息字典，如果刷新失败则返回None
        """
        try:
            logger.info(f"开始刷新用户 {user_id} 的token")
            
            # 构建请求头
            # 确保使用正确的host头
            headers = {
                'User-Agent': 'android(14)',
                'Content-Type': 'application/json',
                'Accept': '*/*',
                'device-uuid': token_info.get('device_uuid', ''),
                'Connection': 'keep-alive',
                'Accept-Language': 'zh-Hans;q=1',
                'byplatform': 'android',
                'device-id': token_info.get('device_id', ''),
                'AppVersionName': '2.8.600',
                'Machine': 'samsung-SM-S9010,14,o',
                'host': 'dev.gapi-user.biya.in',  # 用户相关接口使用正确的host
                'Authorization': token_info.get('Authorization', ''),
                'refresh-token': token_info.get('refresh_token', '')
            }
            
            # 调用刷新接口
            import requests
            import json
            
            url = 'http://192.168.110.81:9080/api/nt/v1/token/refresh?lang=zh-cn&language=zh-cn'
            
            logger.debug(f"发送token刷新请求: {url}")
            logger.debug(f"请求头: {json.dumps(headers, ensure_ascii=False)}")
            
            try:
                response = requests.post(url, headers=headers, json={}, timeout=10)
                
                # 记录响应信息
                logger.debug(f"响应状态码: {response.status_code}")
                logger.debug(f"响应头: {json.dumps(dict(response.headers), ensure_ascii=False)}")
                
                # 特别记录X-Request头
                if 'X-Request' in response.headers:
                    logger.info(f"X-Request: {response.headers['X-Request']}")
                
                if response.status_code == 200:
                    result = response.json()
                    logger.debug(f"响应体: {json.dumps(result, ensure_ascii=False)}")
                    
                    if result.get('code') == 200:
                        # 刷新成功
                        data = result.get('data', {})
                        
                        # 更新token信息
                        new_token_info = token_info.copy()  # 复制原来的token信息
                        
                        if data.get('access_token'):
                            new_token_info['Authorization'] = f"Bearer {data['access_token']}"
                            logger.info(f"更新Authorization token: {data['access_token'][:20]}...")
                        
                        if data.get('refresh_token'):
                            new_token_info['refresh_token'] = data['refresh_token']
                            logger.info(f"更新refresh token: {data['refresh_token'][:20]}...")
                        
                        # 解析JWT的第二部分(payload)
                        try:
                            import base64
                            
                            auth_token = data.get('access_token', '')
                            if auth_token:
                                # 解析JWT的第二部分(payload)
                                payload = auth_token.split('.')[1]
                                # 添加必要的padding
                                payload += '=' * ((4 - len(payload) % 4) % 4)
                                decoded_payload = base64.b64decode(payload).decode('utf-8')
                                token_data = json.loads(decoded_payload)
                                
                                # 获取过期时间
                                exp_time = token_data.get('exp', 0)
                                new_token_info['exp'] = exp_time
                                
                                logger.info(f"新token过期时间: {datetime.fromtimestamp(exp_time)}")
                        except Exception as e:
                            logger.error(f"解析token失败: {e}")
                        
                        logger.info(f"用户 {user_id} 的token刷新成功")
                        return new_token_info
                    else:
                        logger.error(f"刷新token失败: {result.get('msg')}")
                else:
                    logger.error(f"刷新token请求失败，状态码: {response.status_code}")
                    logger.error(f"错误响应: {response.text}")
            except Exception as e:
                logger.error(f"发送刷新请求异常: {e}")
            
            # 如果刷新失败，尝试重新登录
            logger.warning(f"刷新token失败，尝试重新登录")
            
            # 从用户凭证中获取邮箱和密码
            try:
                from src.config.credentials import load_user_credentials
                
                # 加载开平仓和买卖模式的用户凭证
                oc_credentials = load_user_credentials(mode="OC")
                bs_credentials = load_user_credentials(mode="BS")
                
                # 合并用户凭证
                all_credentials = oc_credentials + bs_credentials
                
                # 查找匹配的用户
                user_credential = None
                for credential in all_credentials:
                    if str(credential.get('id')) == str(user_id):
                        user_credential = credential
                        break
                
                if user_credential:
                    email = user_credential.get('email')
                    password = user_credential.get('password', 'by123456')  # 默认密码
                    mode = user_credential.get('mode', 'OC')  # 默认为开平仓模式
                    
                    logger.info(f"尝试重新登录用户: {email}")
                    return self.login_user(email, password, mode)
                else:
                    logger.error(f"找不到用户ID {user_id} 的凭证信息")
            except Exception as e:
                logger.error(f"重新登录异常: {e}")
            
            return None
        except Exception as e:
            logger.error(f"刷新token异常: {e}")
            return None
    
    def check_and_refresh_token_if_needed(self, user_id: str, mode: str = "OC") -> Dict[str, Any]:
        """
        检查并在需要时刷新token
        
        参数:
        - user_id: 用户ID
        - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)
        
        返回:
        - token信息字典，如果token无效且刷新失败则返回None
        """
        # 导入token存储
        from src.utils.token_storage import token_storage
        
        # 获取token信息
        token_info = token_storage.get_token(user_id, mode=mode)
        if not token_info:
            logger.error(f"{mode}模式用户 {user_id} 的token不存在")
            return None
        
        # 检查token是否即将过期
        exp_time = token_info.get('exp', 0)
        current_time = int(datetime.now().timestamp())
        
        # 如果token已过期或即将在5分钟内过期，则刷新
        if exp_time <= current_time + 300:  # 5分钟 = 300秒
            logger.info(f"{mode}模式用户 {user_id} 的token即将过期，尝试刷新")
            new_token_info = self.refresh_token(user_id, token_info)
            if new_token_info:
                # 更新token存储
                token_storage.refresh_token(user_id, new_token_info, mode=mode)
                return new_token_info
            else:
                logger.error(f"{mode}模式用户 {user_id} 的token刷新失败")
                return None
        
        return token_info
    
    def batch_login_users(self, oc_credentials_file=None, bs_credentials_file=None) -> tuple:
        """
        批量登录开平仓和买卖模式用户
        
        参数:
        - oc_credentials_file: 开平仓模式用户凭证文件路径
        - bs_credentials_file: 买卖模式用户凭证文件路径
        
        返回:
        - (开平仓模式成功登录用户数, 买卖模式成功登录用户数)
        """
        # 导入token存储
        from src.utils.token_storage import token_storage
        
        oc_success_count = 0
        bs_success_count = 0
        
        # 清空之前的token
        token_storage.clear_tokens()
        
        # 加载并登录开平仓模式用户
        if oc_credentials_file and os.path.exists(oc_credentials_file):
            try:
                with open(oc_credentials_file, 'r', encoding='utf-8') as f:
                    oc_credentials = json.load(f)
                
                logger.info(f"开始批量登录 {len(oc_credentials)} 个开平仓模式用户")
                
                for credential in oc_credentials:
                    email = credential.get('email')
                    password = credential.get('password', 'by123456')  # 默认密码
                    
                    # 为每个用户创建新的登录实例，确保使用干净的headers
                    token_info = self.login_user(email, password, mode="OC")
                    if token_info:
                        oc_success_count += 1
                
                logger.info(f"批量登录完成，共 {oc_success_count} 个开平仓模式用户登录成功")
            except Exception as e:
                logger.error(f"加载开平仓模式用户凭证文件失败: {e}")
        
        # 加载并登录买卖模式用户
        if bs_credentials_file and os.path.exists(bs_credentials_file):
            try:
                with open(bs_credentials_file, 'r', encoding='utf-8') as f:
                    bs_credentials = json.load(f)
                
                logger.info(f"开始批量登录 {len(bs_credentials)} 个买卖模式用户")
                
                for credential in bs_credentials:
                    email = credential.get('email')
                    password = credential.get('password', 'by123456')  # 默认密码
                    
                    # 为每个用户创建新的登录实例，确保使用干净的headers
                    token_info = self.login_user(email, password, mode="BS")
                    if token_info:
                        bs_success_count += 1
                
                logger.info(f"批量登录完成，共 {bs_success_count} 个买卖模式用户登录成功")
            except Exception as e:
                logger.error(f"加载买卖模式用户凭证文件失败: {e}")
        
        logger.info(f"批量登录完成，共登录 {oc_success_count + bs_success_count} 个用户")
        return oc_success_count, bs_success_count
    
    def _check_all_tokens(self):
        """检查所有token的有效性并刷新即将过期的token"""
        try:
            # 检查开平仓模式token
            self._check_mode_tokens("OC")
            
            # 检查买卖模式token
            self._check_mode_tokens("BS")
        except Exception as e:
            logger.error(f"检查token异常: {e}")
            
    def _check_mode_tokens(self, mode):
        """检查指定模式的token有效性并刷新即将过期的token"""
        try:
            # 导入token存储
            from src.utils.token_storage import token_storage
            
            all_tokens = token_storage.get_all_tokens(mode=mode)
            current_time = int(datetime.now().timestamp())
            
            for user_id, token_info in all_tokens.items():
                exp_time = token_info.get('exp', 0)
                
                # 如果token已过期或即将在10分钟内过期，则刷新
                if exp_time <= current_time + 600:  # 10分钟 = 600秒
                    logger.info(f"定期检查: {mode}模式用户 {user_id} 的token即将过期，尝试刷新")
                    new_token_info = self.refresh_token(user_id, token_info)
                    if new_token_info:
                        # 更新token存储
                        token_storage.refresh_token(user_id, new_token_info, mode=mode)
                        logger.info(f"定期检查: {mode}模式用户 {user_id} 的token刷新成功")
                    else:
                        logger.error(f"定期检查: {mode}模式用户 {user_id} 的token刷新失败")
        except Exception as e:
            logger.error(f"检查{mode}模式token异常: {e}")
    
    def _start_token_check_thread(self):
        """启动token检查线程"""
        def token_check_worker():
            while True:
                try:
                    # 每5分钟检查一次所有token
                    self._check_all_tokens()
                    time.sleep(300)  # 5分钟 = 300秒
                except Exception as e:
                    logger.error(f"Token检查线程异常: {e}")
                    time.sleep(60)  # 发生异常时，1分钟后重试
        
        token_check_thread = threading.Thread(target=token_check_worker, daemon=True)
        token_check_thread.start()
        logger.info("Token检查线程已启动")

# 全局实例
token_manager = TokenManager()
