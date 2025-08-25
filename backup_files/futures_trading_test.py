"""
期货交易性能测试脚本
模拟用户登录、下单和平仓操作
"""

import time
import json
import random
import logging
import queue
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

# 存储已登录用户的token池
token_queue = queue.Queue()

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
            "exception": str(exception)
        }
        
        response = kwargs.get("response")
        if response:
            try:
                error_data["status_code"] = response.status_code
                error_data["response_text"] = response.text[:500]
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
            
            with self.client.post(
                "/api/login", 
                json=credentials,
                catch_response=True,
                name="登录"
            ) as response:
                try:
                    if response.status_code == 200:
                        # 解析响应获取token
                        result = response.json()
                        token = result.get("data", {}).get("token")
                        
                        if token:
                            # 将token存储在用户实例中
                            self.user.token = token
                            # 同时放入全局队列供其他用户使用
                            token_queue.put(token)
                            logger.debug(f"用户 {credentials['username']} 登录成功，获取token")
                            response.success()
                            return
                        else:
                            error_msg = "登录响应中未找到token"
                            logger.warning(error_msg)
                            response.failure(error_msg)
                    else:
                        error_msg = f"登录失败: 状态码 {response.status_code}"
                        logger.warning(error_msg)
                        response.failure(error_msg)
                except Exception as e:
                    error_msg = f"处理登录响应异常: {str(e)}"
                    logger.error(error_msg)
                    response.failure(error_msg)
        else:
            # 如果没有可用凭证，尝试从队列获取已有token
            try:
                self.user.token = token_queue.get(block=False)
                token_queue.put(self.user.token)  # 放回队列供其他用户使用
                logger.debug("从队列获取已有token")
            except queue.Empty:
                logger.warning("无可用凭证且token队列为空")
                # 这里可以设置一个默认token或者跳过后续任务
                self.user.token = None
    
    def get_headers(self):
        """获取带有认证token的请求头"""
        headers = {
            "Content-Type": "application/json"
        }
        
        if hasattr(self.user, 'token') and self.user.token:
            headers["Authorization"] = f"Bearer {self.user.token}"
        
        return headers
    
    @task(3)
    def place_order(self):
        """下单操作"""
        # 检查是否有token
        if not hasattr(self.user, 'token') or not self.user.token:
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
        
        # 构建下单请求
        order_data = {
            "symbol": symbol,
            "price": price,
            "quantity": quantity,
            "direction": direction,
            "orderType": "LIMIT",
            "timeInForce": "GTC"
        }
        
        with self.client.post(
            "/api/orders", 
            json=order_data,
            headers=self.get_headers(),
            catch_response=True,
            name=f"下单-{direction}"
        ) as response:
            try:
                if response.status_code == 200:
                    result = response.json()
                    order_id = result.get("data", {}).get("orderId")
                    
                    if order_id:
                        logger.debug(f"下单成功: {symbol} {direction} {quantity}@{price}, 订单ID: {order_id}")
                        # 存储订单ID供后续使用
                        if not hasattr(self.user, 'orders'):
                            self.user.orders = []
                        self.user.orders.append(order_id)
                        response.success()
                    else:
                        error_msg = "下单响应中未找到订单ID"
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
        # 检查是否有token
        if not hasattr(self.user, 'token') or not self.user.token:
            logger.warning("用户没有token，无法平仓")
            return
        
        # 随机选择期货标的
        symbol = random.choice(FUTURES_SYMBOLS)
        
        with self.client.post(
            "/api/positions/close", 
            json={"symbol": symbol},
            headers=self.get_headers(),
            catch_response=True,
            name=f"平仓-{symbol}"
        ) as response:
            try:
                if response.status_code == 200:
                    logger.debug(f"平仓成功: {symbol}")
                    response.success()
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
        # 检查是否有token
        if not hasattr(self.user, 'token') or not self.user.token:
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
                    positions = response.json().get("data", [])
                    logger.debug(f"查询持仓成功: {len(positions)} 个持仓")
                    response.success()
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
        # 检查是否有token
        if not hasattr(self.user, 'token') or not self.user.token:
            logger.warning("用户没有token，无法查询订单")
            return
        
        with self.client.get(
            "/api/orders", 
            headers=self.get_headers(),
            catch_response=True,
            name="查询订单"
        ) as response:
            try:
                if response.status_code == 200:
                    orders = response.json().get("data", [])
                    logger.debug(f"查询订单成功: {len(orders)} 个订单")
                    response.success()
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
        self.token = None
        self.orders = []

# 如果直接运行此文件，则启动Locust
if __name__ == "__main__":
    # 这里可以添加命令行参数
    import sys
    sys.argv = ["locust", "-f", __file__]
    from locust.main import main
    main()
