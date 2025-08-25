"""
期货交易性能测试脚本（优化版）
模拟用户登录、下单和平仓操作
包含全局token管理、请求头处理和token刷新机制
"""

import time
import json
import random
import logging
import queue
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from locust import HttpUser, task, between, events, TaskSet

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)s - %(name)s - %(levelname)s - %(message)s')
# 已由logger_config导入
# logger = logging.getLogger(__name__)

# 用户凭证池
USER_CREDENTIALS = [
    {"username": f"testuser{i}", "password": "password123"} for i in range(1, 101)
]

# 期货标的列表
FUTURES_SYMBOLS = [
    "CL2306", "GC2306", "SI2306", "HG2306", "PA2306",  # 能源和金属
    "ZC2306", "ZW2306", "ZS2306", "KE2306", "ZM2306",  # 农产品
    "ES2306", "NQ2306", "YM2306", "RTY2306", "EMD2306"  # 指数
]

# 全局Token管理器
class TokenManager:
    """全局Token管理器，处理token的获取、存储和刷新"""
    
    def __init__(self):
        self.tokens = {}  # 用户ID -> token信息
        self.lock = threading.RLock()  # 线程安全锁
        self.token_queue = queue.Queue()  # token队列，用于共享
    
    def get_or_refresh_token(self, client, username=None, password=None):
        """获取或刷新token，避免重复登录"""
        with self.lock:
            # 如果提供了用户名和密码，尝试登录
            if username and password:
                user_id = f"{username}"
                
                # 检查是否已有该用户的token
                if user_id in self.tokens:
                    token_info = self.tokens[user_id]
                    
                    # 检查token是否即将过期
                    exp_time = token_info.get('exp', 0)
                    current_time = int(datetime.now().timestamp())
                    
                    # 如果token还有超过5分钟的有效期，直接返回
                    if exp_time > current_time + 300:  # 5分钟 = 300秒
                        logger.debug(f"Token仍然有效，使用缓存token: {user_id}")
                        return token_info
                    
                    # Token即将过期，尝试刷新
                    logger.info(f"Token即将过期，尝试刷新: {user_id}")
                    refreshed_token = self._refresh_token(client, token_info)
                    if refreshed_token:
                        self.tokens[user_id] = refreshed_token
                        return refreshed_token
                
                # 需要登录获取新token
                logger.info(f"登录获取新token: {username}")
                token_info = self._login(client, username, password)
                if token_info:
                    self.tokens[user_id] = token_info
                    # 将token放入队列供其他用户使用
                    self.token_queue.put(token_info)
                    return token_info
                return None
            
            # 如果没有提供用户名和密码，尝试从队列获取已有token
            try:
                token_info = self.token_queue.get(block=False)
                
                # 检查token是否即将过期
                exp_time = token_info.get('exp', 0)
                current_time = int(datetime.now().timestamp())
                
                # 如果token即将过期，尝试刷新
                if exp_time <= current_time + 300:  # 5分钟 = 300秒
                    logger.info("从队列获取的token即将过期，尝试刷新")
                    refreshed_token = self._refresh_token(client, token_info)
                    if refreshed_token:
                        token_info = refreshed_token
                
                # 放回队列供其他用户使用
                self.token_queue.put(token_info)
                return token_info
            except queue.Empty:
                logger.warning("Token队列为空，无可用token")
                return None
    
    def _login(self, client, username, password):
        """登录并获取token"""
        try:
            # 生成设备信息
            device_id = str(random.randint(100000000, 999999999))
            device_uuid = f"{random.randint(1000, 9999)}-{random.randint(1000, 9999)}-{random.randint(1000, 9999)}-{random.randint(1000, 9999)}"
            
            # 构建登录请求头
            headers = {
                'Content-Type': 'application/json; charset=UTF-8',
                'Accept': '*/*',
                'AppVersionName': '2.8.700',
                'byplatform': 'android',
                'device-id': device_id,
                'device-uuid': device_uuid,
                'Machine': 'samsung-SM-S9010,14,o',
                'User-Agent': 'android(14)'
            }
            
            # 构建登录请求体
            login_data = {
                "username": username,
                "password": password,
                "device_info": {
                    "device_id": device_id,
                    "device_uuid": device_uuid,
                    "platform": "android",
                    "app_version": "2.8.700"
                }
            }
            
            # 发送登录请求
            with client.post(
                "/api/login", 
                headers=headers,
                json=login_data,
                catch_response=True,
                name="登录"
            ) as response:
                if response.status_code == 200:
                    result = response.json()
                    if result.get('code') == 200:
                        data = result.get('data', {})
                        
                        # 提取token信息
                        access_token = data.get('access_token', '')
                        refresh_token = data.get('refresh_token', '')
                        expires_in = data.get('expires_in', 3600)
                        
                        # 计算过期时间
                        current_time = int(datetime.now().timestamp())
                        exp_time = current_time + expires_in
                        
                        # 构建token信息
                        token_info = {
                            'authorization': f"Bearer {access_token}",
                            'refresh_token': refresh_token,
                            'device_id': device_id,
                            'device_uuid': device_uuid,
                            'exp': exp_time,
                            'user_id': data.get('user_id', ''),
                            'username': username
                        }
                        
                        logger.info(f"登录成功: {username}")
                        response.success()
                        return token_info
                    else:
                        error_msg = f"登录失败: {result.get('msg', '未知错误')}"
                        logger.warning(error_msg)
                        response.failure(error_msg)
                        return None
                else:
                    error_msg = f"登录请求失败: 状态码 {response.status_code}"
                    logger.warning(error_msg)
                    response.failure(error_msg)
                    return None
        except Exception as e:
            logger.error(f"登录异常: {str(e)}")
            return None
    
    def _refresh_token(self, client, token_info):
        """刷新token"""
        try:
            # 提取当前token信息
            auth_token = token_info.get('authorization', '')
            refresh_token_value = token_info.get('refresh_token', '')
            device_id = token_info.get('device_id', '')
            device_uuid = token_info.get('device_uuid', '')
            
            if not auth_token or not refresh_token_value:
                logger.error("缺少必要的token信息，无法刷新")
                return None
            
            # 构建刷新token请求头
            headers = {
                'Content-Type': 'application/json; charset=UTF-8',
                'Accept': '*/*',
                'AppVersionName': '2.8.700',
                'Authorization': auth_token,
                'byplatform': 'android',
                'device-id': device_id,
                'device-uuid': device_uuid,
                'Machine': 'samsung-SM-S9010,14,o',
                'refresh-token': refresh_token_value,
                'timestamp': str(int(datetime.now().timestamp() * 1000)),
                'User-Agent': 'android(14)'
            }
            
            # 发送刷新token请求
            with client.post(
                "/api/refresh/token", 
                headers=headers,
                catch_response=True,
                name="刷新Token"
            ) as response:
                if response.status_code == 200:
                    result = response.json()
                    if result.get('code') == 200:
                        data = result.get('data', {})
                        
                        # 提取新token信息
                        new_access_token = data.get('access_token', '')
                        new_refresh_token = data.get('refresh_token', '')
                        expires_in = data.get('expires_in', 3600)
                        
                        # 更新token信息
                        updated_token_info = token_info.copy()
                        
                        # 只在有新值时更新
                        if new_access_token:
                            updated_token_info['authorization'] = f"Bearer {new_access_token}"
                        
                        if new_refresh_token:
                            updated_token_info['refresh_token'] = new_refresh_token
                        
                        # 更新过期时间
                        current_time = int(datetime.now().timestamp())
                        updated_token_info['exp'] = current_time + expires_in
                        
                        logger.info(f"Token刷新成功: {token_info.get('username', 'unknown')}")
                        response.success()
                        return updated_token_info
                    else:
                        error_msg = f"Token刷新失败: {result.get('msg', '未知错误')}"
                        logger.warning(error_msg)
                        response.failure(error_msg)
                        return None
                else:
                    error_msg = f"Token刷新请求失败: 状态码 {response.status_code}"
                    logger.warning(error_msg)
                    response.failure(error_msg)
                    return None
        except Exception as e:
            logger.error(f"刷新token异常: {str(e)}")
            return None

# 创建全局token管理器实例
token_manager = TokenManager()

# 记录错误响应
error_responses = []

@events.request.add_listener
def request_handler(request_type, name, response_time, response_length, exception, **kwargs):
    """请求事件监听器，记录异常请求"""
    if exception:
        error_data = {
            "request_type": request_type,
            "name": name,
            "response_time": response_time,
            "exception": str(exception),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
        }
        
        response = kwargs.get("response")
        if response:
            try:
                error_data["status_code"] = response.status_code
                error_data["response_text"] = response.text[:500]  # 限制长度
            except Exception as e:
                error_data["response_error"] = str(e)
        
        error_responses.append(error_data)
        logger.error(f"请求异常: {error_data}")

class UserBehavior(TaskSet):
    """用户行为任务集"""
    
    def on_start(self):
        """用户开始时执行登录"""
        self.login()
    
    def login(self):
        """用户登录并获取token"""
        if len(USER_CREDENTIALS) > 0:
            # 随机选择一个用户凭证
            credentials = random.choice(USER_CREDENTIALS)
            
            # 使用token管理器获取或刷新token
            user_info = token_manager.get_or_refresh_token(
                self.client,
                username=credentials['username'],
                password=credentials['password']
            )
            
            if user_info:
                # 将token存储在用户实例中
                self.user.token_info = user_info
                logger.debug(f"用户 {credentials['username']} 登录成功，获取token")
            else:
                logger.warning(f"用户 {credentials['username']} 登录失败")
                # 尝试从token管理器获取任意可用token
                self.user.token_info = token_manager.get_or_refresh_token(self.client)
        else:
            # 如果没有可用凭证，尝试从token管理器获取任意可用token
            self.user.token_info = token_manager.get_or_refresh_token(self.client)
            if not self.user.token_info:
                logger.warning("无可用凭证且token队列为空")
    
    def get_headers(self):
        """获取带有认证token的请求头"""
        current_time = int(datetime.now().timestamp() * 1000)
        
        headers = {
            "Content-Type": "application/json; charset=UTF-8",
            "Accept": "*/*",
            "AppVersionName": "2.8.700",
            "byplatform": "android",
            "Machine": "samsung-SM-S9010,14,o",
            "timestamp": str(current_time),
            "User-Agent": "android(14)"
        }
        
        # 添加认证信息
        if hasattr(self.user, 'token_info') and self.user.token_info:
            token_info = self.user.token_info
            headers["Authorization"] = token_info.get('authorization', '')
            headers["device-id"] = token_info.get('device_id', '')
            headers["device-uuid"] = token_info.get('device_uuid', '')
            headers["refresh-token"] = token_info.get('refresh_token', '')
            # 添加签名（实际应用中可能需要根据请求内容生成）
            headers["sign"] = f"{random.randint(1000000000, 9999999999):X}"
        
        return headers
    
    def check_and_refresh_token_if_needed(self):
        """检查并在需要时刷新token"""
        if not hasattr(self.user, 'token_info') or not self.user.token_info:
            logger.warning("用户没有token信息，尝试重新登录")
            self.login()
            return
        
        # 检查token是否即将过期
        token_info = self.user.token_info
        exp_time = token_info.get('exp', 0)
        current_time = int(datetime.now().timestamp())
        
        # 如果token还有不到5分钟过期，刷新token
        if exp_time <= current_time + 300:  # 5分钟 = 300秒
            logger.info("Token即将过期，尝试刷新")
            refreshed_token = token_manager.get_or_refresh_token(self.client)
            if refreshed_token:
                self.user.token_info = refreshed_token
                logger.info("Token刷新成功")
            else:
                logger.warning("Token刷新失败，尝试重新登录")
                self.login()
    
    @task(3)
    def place_order(self):
        """下单操作"""
        # 检查并在需要时刷新token
        self.check_and_refresh_token_if_needed()
        
        # 检查是否有token
        if not hasattr(self.user, 'token_info') or not self.user.token_info:
            logger.warning("用户没有token，无法下单")
            return
        
        # 随机选择期货标的
        symbol = random.choice(FUTURES_SYMBOLS)
        # 随机生成价格（模拟市场价格上下浮动）
        price = round(random.uniform(50, 200), 2)
        # 随机生成数量
        quantity = random.randint(1, 10)
        # 随机选择买入或卖出
        direction = random.choice(["BUY", "SELL"])
        # 随机选择订单类型
        order_type = random.choice(["LIMIT", "MARKET"])
        # 随机选择有效期
        time_in_force = random.choice(["GTC", "IOC", "FOK"])
        
        # 构建下单请求
        order_data = {
            "symbol": symbol,
            "price": price if order_type == "LIMIT" else 0,
            "quantity": quantity,
            "direction": direction,
            "orderType": order_type,
            "timeInForce": time_in_force,
            "clientOrderId": f"test_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
        }
        
        with self.client.post(
            "/api/orders", 
            json=order_data,
            headers=self.get_headers(),
            catch_response=True,
            name=f"下单-{direction}-{order_type}"
        ) as response:
            try:
                if response.status_code == 200:
                    result = response.json()
                    if result.get('code') == 200:
                        order_id = result.get('data', {}).get('orderId')
                        
                        if order_id:
                            logger.debug(f"下单成功: {symbol} {direction} {quantity}@{price}, 订单ID: {order_id}")
                            # 存储订单ID供后续使用
                            if not hasattr(self.user, 'orders'):
                                self.user.orders = []
                            self.user.orders.append({
                                'orderId': order_id,
                                'symbol': symbol,
                                'direction': direction,
                                'quantity': quantity,
                                'price': price,
                                'orderType': order_type
                            })
                            response.success()
                        else:
                            error_msg = "下单响应中未找到订单ID"
                            logger.warning(error_msg)
                            response.failure(error_msg)
                    else:
                        error_msg = f"下单失败: {result.get('msg', '未知错误')}"
                        logger.warning(error_msg)
                        response.failure(error_msg)
                else:
                    error_msg = f"下单失败: 状态码 {response.status_code}"
                    logger.warning(error_msg)
                    response.failure(error_msg)
            except Exception as e:
                error_msg = f"处理下单响应异常: {str(e)}"
                logger.error(error_msg)
                response.failure(error_msg)
    
    @task(2)
    def close_position(self):
        """平仓操作"""
        # 检查并在需要时刷新token
        self.check_and_refresh_token_if_needed()
        
        # 检查是否有token
        if not hasattr(self.user, 'token_info') or not self.user.token_info:
            logger.warning("用户没有token，无法平仓")
            return
        
        # 随机选择期货标的
        symbol = random.choice(FUTURES_SYMBOLS)
        # 随机生成数量
        quantity = random.randint(1, 5)
        # 随机选择平仓方向（与开仓相反）
        direction = random.choice(["BUY", "SELL"])
        
        # 构建平仓请求
        close_data = {
            "symbol": symbol,
            "quantity": quantity,
            "direction": direction,
            "positionClose": True,  # 标记为平仓操作
            "clientOrderId": f"close_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
        }
        
        with self.client.post(
            "/api/positions/close", 
            json=close_data,
            headers=self.get_headers(),
            catch_response=True,
            name=f"平仓-{symbol}-{direction}"
        ) as response:
            try:
                if response.status_code == 200:
                    result = response.json()
                    if result.get('code') == 200:
                        logger.debug(f"平仓成功: {symbol} {direction} {quantity}")
                        response.success()
                    else:
                        error_msg = f"平仓失败: {result.get('msg', '未知错误')}"
                        logger.warning(error_msg)
                        response.failure(error_msg)
                else:
                    error_msg = f"平仓失败: 状态码 {response.status_code}"
                    logger.warning(error_msg)
                    response.failure(error_msg)
            except Exception as e:
                error_msg = f"处理平仓响应异常: {str(e)}"
                logger.error(error_msg)
                response.failure(error_msg)
    
    @task(1)
    def query_positions(self):
        """查询持仓"""
        # 检查并在需要时刷新token
        self.check_and_refresh_token_if_needed()
        
        # 检查是否有token
        if not hasattr(self.user, 'token_info') or not self.user.token_info:
            logger.warning("用户没有token，无法查询持仓")
            return
        
        with self.client.get(
            "/api/positions", 
            headers=self.get_headers(),
            catch_response=True,
            name="查询持仓"
        ) as response:
            try:
                if response.status_code == 200:
                    result = response.json()
                    if result.get('code') == 200:
                        positions = result.get('data', [])
                        logger.debug(f"查询持仓成功: {len(positions)} 个持仓")
                        response.success()
                    else:
                        error_msg = f"查询持仓失败: {result.get('msg', '未知错误')}"
                        logger.warning(error_msg)
                        response.failure(error_msg)
                else:
                    error_msg = f"查询持仓失败: 状态码 {response.status_code}"
                    logger.warning(error_msg)
                    response.failure(error_msg)
            except Exception as e:
                error_msg = f"处理查询持仓响应异常: {str(e)}"
                logger.error(error_msg)
                response.failure(error_msg)
    
    @task(1)
    def query_orders(self):
        """查询订单"""
        # 检查并在需要时刷新token
        self.check_and_refresh_token_if_needed()
        
        # 检查是否有token
        if not hasattr(self.user, 'token_info') or not self.user.token_info:
            logger.warning("用户没有token，无法查询订单")
            return
        
        # 构建查询参数
        query_params = {
            "page": 1,
            "pageSize": 20,
            "status": "ALL"  # 查询所有状态的订单
        }
        
        with self.client.get(
            "/api/orders", 
            params=query_params,
            headers=self.get_headers(),
            catch_response=True,
            name="查询订单"
        ) as response:
            try:
                if response.status_code == 200:
                    result = response.json()
                    if result.get('code') == 200:
                        orders = result.get('data', {}).get('list', [])
                        logger.debug(f"查询订单成功: {len(orders)} 个订单")
                        response.success()
                    else:
                        error_msg = f"查询订单失败: {result.get('msg', '未知错误')}"
                        logger.warning(error_msg)
                        response.failure(error_msg)
                else:
                    error_msg = f"查询订单失败: 状态码 {response.status_code}"
                    logger.warning(error_msg)
                    response.failure(error_msg)
            except Exception as e:
                error_msg = f"处理查询订单响应异常: {str(e)}"
                logger.error(error_msg)
                response.failure(error_msg)

class FuturesTrader(HttpUser):
    """期货交易用户类"""
    tasks = [UserBehavior]
    wait_time = between(1, 3)  # 任务间等待1-3秒
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.token_info = None
        self.orders = []

# 如果直接运行此文件，则启动Locust
if __name__ == "__main__":
    # 这里可以添加命令行参数
    import sys
    sys.argv = ["locust", "-f", __file__]
    from locust.main import main
    main()
