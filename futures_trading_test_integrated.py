"""
期货交易性能测试 - 集成版
集成了用户登录、行情获取和交易功能
"""

import os
import json
import time
import queue
import random
import logging
import threading
import argparse
from typing import Dict, Any, List, Optional
from datetime import datetime

from locust import HttpUser, TaskSet, task, between, events
from futures_market_price import FuturesMarketPrice
from futures_order import FuturesOrder
from token_storage import token_storage
from futures_position import futures_position

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("futures_trading_test.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 全局Token管理器
class TokenManager:
    """Token管理器，负责管理和刷新用户Token"""
    
    def __init__(self):
        """初始化Token管理器"""
        self.tokens = {}  # 用户ID -> token信息
        self.lock = threading.RLock()  # 线程安全锁
        self.token_queue = queue.Queue()  # token队列，用于共享
    
    def add_token(self, user_id, token_info):
        """添加用户Token"""
        with self.lock:
            self.tokens[user_id] = token_info
            # 将token信息放入队列，用于共享
            try:
                self.token_queue.put_nowait(token_info)
            except queue.Full:
                logger.warning("Token队列已满，无法添加更多Token")
    
    def get_token(self, user_id=None):
        """获取用户Token"""
        if user_id:
            with self.lock:
                return self.tokens.get(user_id)
        else:
            # 如果没有指定用户ID，从tokens字典中获取第一个可用的Token
            with self.lock:
                if self.tokens:
                    # 返回第一个可用的token
                    return list(self.tokens.values())[0]
                else:
                    logger.warning("Token字典为空")
                    return None
    
    def refresh_token(self, user_id, token_info):
        """刷新用户Token"""
        with self.lock:
            self.tokens[user_id] = token_info
            # 更新队列中的token
            # 这里简化处理，实际可能需要更复杂的队列管理
            # 比如找到并替换队列中对应的token
    
    def get_or_refresh_token(self, client, user_id=None):
        """获取Token，如果即将过期则刷新"""
        token_info = self.get_token(user_id)
        if not token_info:
            logger.error("未找到可用Token")
            return None
        
        # 检查Token是否即将过期
        exp_time = token_info.get('exp', 0)
        current_time = int(datetime.now().timestamp())
        
        if exp_time <= current_time + 300:  # 5分钟 = 300秒
            logger.info("Token即将过期，尝试刷新")
            # 实现Token刷新逻辑
            # ...
            
        return token_info
    
    def get_available_token_count(self):
        """获取可用Token数量"""
        with self.lock:
            return len(self.tokens)

# 全局实例
token_manager = TokenManager()
market_price = FuturesMarketPrice()
futures_order = FuturesOrder()

class UserBehavior(TaskSet):
    """用户行为模拟"""
    
    def on_start(self):
        """用户开始时执行登录或获取已有token"""
        # 从token存储获取已登录的token
        self.user.token_info = token_storage.get_token()
        if not self.user.token_info:
            logger.error("无法获取Token，用户无法执行操作")
        
        # 初始化用户状态
        self.user.last_order_time = 0  # 上次下单时间
        self.user.wait_until = 0  # 等待到此时间再执行下一步操作
        self.user.waiting_for_close = False  # 是否正在等待全平
    
    def check_and_refresh_token_if_needed(self):
        """检查并在需要时刷新token"""
        if not hasattr(self.user, 'token_info') or not self.user.token_info:
            logger.error("用户没有Token信息")
            return False
            
        token_info = self.user.token_info
        exp_time = token_info.get('exp', 0)
        current_time = int(datetime.now().timestamp())
        
        if exp_time <= current_time + 300:  # 5分钟 = 300秒
            logger.info("Token即将过期，尝试刷新")
            # 实现Token刷新逻辑
            # ...
            return True
        
        return True
        
    def should_wait(self):
        """检查是否需要等待"""
        current_time = time.time()
        if current_time < self.user.wait_until:
            return True
        return False
    
    def check_positions(self):
        """检查持仓状态，决定下一步操作"""
        if not self.check_and_refresh_token_if_needed():
            return False
            
        # 构建用户信息
        user_info = {
            'Authorization': self.user.token_info.get('Authorization', ''),
            'device_id': self.user.token_info.get('device_id', ''),
            'device_uuid': self.user.token_info.get('device_uuid', ''),
            'refresh_token': self.user.token_info.get('refresh_token', '')
        }
        
        # 检查是否有持仓
        has_positions = futures_position.has_positions(user_info)
        
        # 如果有持仓且不是在等待全平状态，则设置等待全平
        if has_positions and not self.user.waiting_for_close:
            # 立即执行全平，不再等待
            # 这样可以避免持仓时间过长，提高测试效率
            self.user.waiting_for_close = True
            logger.info(f"用户有持仓，立即执行一键全平")
            # 立即调用全平方法
            self.close_all_positions()
            return False
        
        # 如果没有持仓，可以继续下单
        if not has_positions:
            self.user.waiting_for_close = False
            return True
            
        return False
    
    def get_headers(self, host=None):
        """获取带有认证token的请求头"""
        if not hasattr(self.user, 'token_info') or not self.user.token_info:
            logger.error("用户没有Token信息，无法构建请求头")
            return {}
            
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
        
        token_info = self.user.token_info
        headers["Authorization"] = token_info.get('Authorization', '')
        headers["device-id"] = token_info.get('device_id', '')
        headers["device-uuid"] = token_info.get('device_uuid', '')
        headers["refresh-token"] = token_info.get('refresh_token', '')
        headers["sign"] = f"{random.randint(1000000000, 9999999999):X}"
        
        if host:
            headers["Host"] = host
        
        return headers
    
    @task(1)
    def get_market_price(self):
        """获取行情价格"""
        if not self.check_and_refresh_token_if_needed():
            return
        
        # 随机选择一个标的
        symbol = random.choice(market_price.symbols)
        
        # 构建用户信息
        user_info = {
            'Authorization': self.user.token_info.get('Authorization', ''),
            'device_id': self.user.token_info.get('device_id', ''),
            'device-uuid': self.user.token_info.get('device_uuid', ''),
            'refresh-token': self.user.token_info.get('refresh_token', '')
        }
        
        # 记录开始时间
        start_time = time.time()
        exception = None
        response = None
        
        try:
            # 获取行情价格
            response = market_price.get_market_price(symbol=symbol, user_info=user_info)
            
            if response and response.get('code') == 200:
                # 将行情数据保存到用户对象，供下单使用
                self.user.market_data = response
            else:
                exception = Exception(f"获取行情失败: {response}")
        except Exception as e:
            exception = e
        
        # 计算请求时间
        request_time = int((time.time() - start_time) * 1000)
        
        # 向Locust报告请求结果
        if exception:
            events.request.fire(
                request_type="GET",
                name="获取行情价格",
                response_time=request_time,
                response_length=0,
                exception=exception,
            )
        else:
            events.request.fire(
                request_type="GET",
                name="获取行情价格",
                response_time=request_time,
                response_length=len(str(response)),
                exception=None,
            )
    
    @task(2)
    def place_order(self):
        """下单"""
        # 检查是否需要等待
        if self.should_wait():
            return
            
        # 如果正在等待全平，则执行全平操作
        if self.user.waiting_for_close:
            self.close_all_positions()
            return
            
        # 检查持仓状态，决定是否可以下单
        if not self.check_positions():
            return
            
        if not self.check_and_refresh_token_if_needed():
            return
        
        # 随机选择一个标的
        symbol = random.choice(futures_order.symbols)
        
        # 构建用户信息
        user_info = {
            'Authorization': self.user.token_info.get('Authorization', ''),
            'device_id': self.user.token_info.get('device_id', ''),
            'device-uuid': self.user.token_info.get('device_uuid', ''),
            'refresh-token': self.user.token_info.get('refresh_token', '')
        }
        
        # 如果用户对象中有行情数据，使用它；否则重新获取
        market_data = getattr(self.user, 'market_data', None)
        if not market_data or market_data.get('data', {}).get('contractCode') != symbol:
            market_data = market_price.get_market_price(symbol=symbol, user_info=user_info)
            if market_data and market_data.get('code') == 200:
                self.user.market_data = market_data
        
        # 随机选择交易类型
        trade_type = random.choice(["OL", "OS"])  # OL(开多)、OS(开空)
        
        # 随机选择数量
        quantity = random.randint(1, 5)
        
        # 记录开始时间
        start_time = time.time()
        exception = None
        response = None
        
        try:
            # 下单
            response = futures_order.place_order(
                user_info=user_info,
                market_data=market_data,
                symbol=symbol,
                trade_type=trade_type,
                order_type="LMT",
                quantity=quantity,
                time_in_force="DAY",
                mode="OC"
            )
            
            # 下单成功后，记录下单时间
            if response and response.get('code') == 200:
                self.user.last_order_time = time.time()
                
                # 根据交易场景设置合理的等待时间
                # 使用加权随机选择：80%概率短等待，20%概率长等待
                if random.random() < 0.8:  # 80%概率
                    # 短等待：10-60秒，模拟快速交易
                    wait_time = random.randint(10, 60)
                else:  # 20%概率
                    # 中等等待：1-5分钟，模拟观察行情后交易
                    wait_time = random.randint(60, 300)
                
                self.user.wait_until = time.time() + wait_time
                self.user.waiting_for_close = True
                logger.info(f"下单成功，{wait_time}秒后将执行一键全平")
            
            if response and response.get('code') == 200:
                # 将订单ID保存到用户对象，供后续撤单使用
                data = response.get('data')
                # 如果data是字符串，则直接作为订单ID
                if isinstance(data, str):
                    order_id = data
                # 如果data是字典，则尝试获取order_id字段
                elif isinstance(data, dict):
                    order_id = data.get('order_id')
                else:
                    order_id = None
                    logger.warning(f"未知的响应数据格式: {data}")
                
                if order_id:
                    if not hasattr(self.user, 'orders'):
                        self.user.orders = []
                    self.user.orders.append({
                        'symbol': symbol,
                        'orderId': order_id,
                        'time': time.time()
                    })
                # 最多保存10个订单
                if len(self.user.orders) > 10:
                    self.user.orders = self.user.orders[-10:]
            else:
                exception = Exception(f"下单失败: {response}")
        except Exception as e:
            exception = e
        
        # 计算请求时间
        request_time = int((time.time() - start_time) * 1000)
        
        # 向Locust报告请求结果
        if exception:
            events.request.fire(
                request_type="POST",
                name="下单",
                response_time=request_time,
                response_length=0,
                exception=exception,
            )
        else:
            events.request.fire(
                request_type="POST",
                name="下单",
                response_time=request_time,
                response_length=len(str(response)),
                exception=None,
            )
    
    @task(1)
    def cancel_order(self):
        """撤单"""
        if not self.check_and_refresh_token_if_needed():
            return
        
        # 检查是否有可撤销的订单
        if not hasattr(self.user, 'orders') or not self.user.orders:
            return
        
        # 选择最近的一个订单
        order = self.user.orders[-1]
        symbol = order['symbol']
        order_id = order['orderId']
        
        # 构建用户信息
        user_info = {
            'Authorization': self.user.token_info.get('Authorization', ''),
            'device_id': self.user.token_info.get('device_id', ''),
            'device-uuid': self.user.token_info.get('device_uuid', ''),
            'refresh-token': self.user.token_info.get('refresh_token', '')
        }
        
        # 记录开始时间
        start_time = time.time()
        exception = None
        response = None
        
        try:
            # 撤单
            response = futures_order.cancel_order(
                user_info=user_info,
                order_id=order_id,
                symbol=symbol
            )
            
            if response and response.get('code') == 200:
                # 从订单列表中移除已撤销的订单
                self.user.orders.remove(order)
            else:
                exception = Exception(f"撤单失败: {response}")
        except Exception as e:
            exception = e
        
        # 计算请求时间
        request_time = int((time.time() - start_time) * 1000)
        
        # 向Locust报告请求结果
        if exception:
            events.request.fire(
                request_type="POST",
                name="撤单",
                response_time=request_time,
                response_length=0,
                exception=exception,
            )
        else:
            events.request.fire(
                request_type="POST",
                name="撤单",
                response_time=request_time,
                response_length=len(str(response)),
                exception=None,
            )
    
    @task(1)
    def get_position(self):
        """获取持仓信息"""
        if not self.check_and_refresh_token_if_needed():
            return
        
        # 随机选择一个标的
        symbol = random.choice(futures_order.symbols)
        
        # 构建用户信息
        user_info = {
            'Authorization': self.user.token_info.get('Authorization', ''),
            'device_id': self.user.token_info.get('device_id', ''),
            'device-uuid': self.user.token_info.get('device_uuid', ''),
            'refresh-token': self.user.token_info.get('refresh_token', '')
        }
        
        # 记录开始时间
        start_time = time.time()
        exception = None
        response = None
        
        try:
            # 获取持仓信息
            response = futures_order.get_position(
                user_info=user_info,
                symbol=symbol
            )
            
            if response and response.get('code') == 200:
                # 将持仓信息保存到用户对象
                self.user.position = response.get('data', {})
            else:
                exception = Exception(f"获取持仓失败: {response}")
        except Exception as e:
            exception = e
        
        # 计算请求时间
        request_time = int((time.time() - start_time) * 1000)
        
        # 向Locust报告请求结果
        if exception:
            events.request.fire(
                request_type="GET",
                name="获取持仓信息",
                response_time=request_time,
                response_length=0,
                exception=exception,
            )
        else:
            events.request.fire(
                request_type="GET",
                name="获取持仓信息",
                response_time=request_time,
                response_length=len(str(response)),
                exception=None,
            )
    
    def close_all_positions(self):
        """一键全平（强平所有持仓）"""
        if not self.check_and_refresh_token_if_needed():
            return
        
        # 构建用户信息
        user_info = {
            'Authorization': self.user.token_info.get('Authorization', ''),
            'device_id': self.user.token_info.get('device_id', ''),
            'device-uuid': self.user.token_info.get('device_uuid', ''),
            'refresh-token': self.user.token_info.get('refresh_token', '')
        }
        
        # 记录开始时间
        start_time = time.time()
        exception = None
        response = None
        
        try:
            # 一键全平
            response = futures_position.close_all_positions(user_info)
            
            if response and response.get('code') == 200:
                logger.info(f"一键全平成功")
                # 重置等待状态
                self.user.waiting_for_close = False
                # 设置随机等待时间，避免立即下单
                # 使用更合理的等待时间：1-10秒
                wait_time = random.randint(1, 10)
                self.user.wait_until = time.time() + wait_time
                logger.info(f"全平成功，{wait_time}秒后可以继续下单")
            else:
                exception = Exception(f"一键全平失败: {response}")
                # 如果全平失败，重新检查持仓状态
                self.user.waiting_for_close = False
        except Exception as e:
            exception = e
            # 如果全平异常，重新检查持仓状态
            self.user.waiting_for_close = False
        
        # 计算请求时间
        request_time = int((time.time() - start_time) * 1000)
        
        # 向Locust报告请求结果
        if exception:
            events.request.fire(
                request_type="POST",
                name="一键全平",
                response_time=request_time,
                response_length=0,
                exception=exception,
            )
        else:
            events.request.fire(
                request_type="POST",
                name="一键全平",
                response_time=request_time,
                response_length=len(str(response)) if response else 0,
                exception=None,
            )
    
    @task(1)
    def close_position(self):
        """平仓"""
        # 如果使用一键全平功能，则不再单独平仓
        if hasattr(self.user, 'waiting_for_close') and self.user.waiting_for_close:
            return
            
        if not self.check_and_refresh_token_if_needed():
            return
        
        # 检查是否有持仓信息
        if not hasattr(self.user, 'position'):
            # 先获取持仓信息
            self.get_position()
            # 如果还是没有持仓信息，直接返回
            if not hasattr(self.user, 'position'):
                return
        
        # 检查是否有持仓
        position = self.user.position
        long_qty = position.get('longQty', 0)
        short_qty = position.get('shortQty', 0)
        
        if long_qty <= 0 and short_qty <= 0:
            return
        
        # 获取标的
        symbol = position.get('symbol')
        if not symbol:
            return
        
        # 构建用户信息
        user_info = {
            'Authorization': self.user.token_info.get('Authorization', ''),
            'device_id': self.user.token_info.get('device_id', ''),
            'device-uuid': self.user.token_info.get('device_uuid', ''),
            'refresh-token': self.user.token_info.get('refresh_token', '')
        }
        
        # 获取行情数据
        market_data = market_price.get_market_price(symbol=symbol, user_info=user_info)
        
        # 记录开始时间
        start_time = time.time()
        exception = None
        response = None
        
        try:
            # 平仓
            response = futures_order.close_position(
                user_info=user_info,
                symbol=symbol,
                market_data=market_data
            )
            
            if not response or response.get('code') != 200:
                exception = Exception(f"平仓失败: {response}")
        except Exception as e:
            exception = e
        
        # 计算请求时间
        request_time = int((time.time() - start_time) * 1000)
        
        # 向Locust报告请求结果
        if exception:
            events.request.fire(
                request_type="POST",
                name="平仓",
                response_time=request_time,
                response_length=0,
                exception=exception,
            )
        else:
            events.request.fire(
                request_type="POST",
                name="平仓",
                response_time=request_time,
                response_length=len(str(response)),
                exception=None,
            )

class FuturesUser(HttpUser):
    """期货交易用户"""
    tasks = [UserBehavior]
    wait_time = between(1, 5)  # 用户执行任务之间等待1-5秒

def login_users(user_credentials):
    """批量登录用户"""
    logger.info(f"开始批量登录 {len(user_credentials)} 个用户")
    
    # 清空之前的token
    token_storage.clear_tokens()
    
    # 使用示例token（基于实际curl示例中的token）
    for i, credential in enumerate(user_credentials):
        # 获取用户信息
        user_id = credential.get('id')
        email = credential.get('email')
        
        # 使用示例token
        token_info = {
            'Authorization': 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhcmVhIjoiIiwiY3JlYXRlZF9hdCI6IiIsImRldmljZV9pZCI6NzM1NDUyNTQ0LCJlbWFpbCI6ImZ1dHVyZTA5NEB0ZW1sLm5ldCIsImV4cCI6MTc1ODM2ODY0NywiaWF0IjoxNzU1Nzc2NjQ3LCJpZCI6MjMxNDcxMTEsImlzX2lkZW50aXR5IjowLCJqdGkiOiIwMjIyYTZmYS0yY2FmLTRkODktOWI4ZS0wMmM5Y2QwNDhhMjIiLCJtb2JpbGUiOiIifQ.szR64kEog294yM9DuASKxUYwC9-45skoMCSSCPZgn-0',
            'device_id': '735452544',
            'device_uuid': f'2f95a81c68c4139e7aa1f436f21542815-{i}',
            'refresh_token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3NTgzNjg2NDcsImlhdCI6MTc1NTc3NjY0NywianRpIjoiZjFkODg0ZTEtZGRjMC00N2QzLTk4OGEtYWZiYWE4ZTIzM2YzIn0.rPGPxqEiVVGORTKRvtFdQubCAGbu3joEax35z0V5yHg',
            'exp': int(datetime.now().timestamp()) + 3600  # 1小时后过期
        }
        
        # 添加到token存储
        token_storage.add_token(user_id, token_info)
        
        logger.info(f"用户 {email} 登录成功")
    
    logger.info(f"批量登录完成，共 {token_storage.get_token_count()} 个用户登录成功")

def run_futures_test(host, users, spawn_rate, run_time, test_type="concurrent"):
    """运行期货交易测试"""
    import subprocess
    import sys
    
    # 加载用户凭证
    user_credentials = []
    try:
        with open("user_credentials.json", "r") as f:
            user_credentials = json.load(f)
    except FileNotFoundError:
        logger.warning("未找到用户凭证文件，使用示例凭证")
        # 创建示例用户凭证
        user_credentials = [
            {"id": 1001, "email": "user1@example.com", "password": "password1"},
            {"id": 1002, "email": "user2@example.com", "password": "password2"},
            # 更多用户...
        ]
        # 保存示例凭证
        with open("user_credentials.json", "w") as f:
            json.dump(user_credentials, f, indent=2)
    
    # 批量登录阶段
    logger.info("开始批量用户登录...")
    login_users(user_credentials)
    logger.info(f"批量登录完成，共登录 {len(user_credentials)} 个用户")
    
    # 统一测试阶段
    logger.info(f"开始{test_type}测试...")
    
    # 构建Locust命令
    locust_cmd = [
        sys.executable, "-m", "locust",
        "-f", __file__,
        "--host", host,
        "--headless",
        "-u", str(users),
        "-r", str(spawn_rate),
        "--run-time", run_time,
        "--html", f"futures_test_{test_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    ]
    
    # 运行Locust
    try:
        subprocess.run(locust_cmd, check=True)
        logger.info(f"{test_type}测试完成")
    except subprocess.CalledProcessError as e:
        logger.error(f"{test_type}测试失败: {e}")
    except KeyboardInterrupt:
        logger.info("测试被用户中断")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='期货交易性能测试')
    parser.add_argument('--host', default='http://192.168.110.190:32035', help='API主机地址')
    parser.add_argument('--users', type=int, default=10, help='并发用户数')
    parser.add_argument('--spawn-rate', type=int, default=1, help='每秒增加的用户数')
    parser.add_argument('--run-time', default='1m', help='测试运行时间，如1m, 5m, 1h')
    parser.add_argument('--type', choices=['concurrent', 'fatigue'], default='concurrent', help='测试类型：并发测试或疲劳测试')
    
    args = parser.parse_args()
    
    # 运行测试
    run_futures_test(args.host, args.users, args.spawn_rate, args.run_time, args.type)
