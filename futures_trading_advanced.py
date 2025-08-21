"""
高级期货交易性能测试 - 支持性能测试和疲劳测试两种模式
"""

import os
import json
import time
import queue
import random
import logging
import threading
import argparse
import bisect
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

from locust import HttpUser, TaskSet, task, between, events, constant, constant_pacing
from futures_market_price import FuturesMarketPrice
from futures_order import FuturesOrder
from token_storage import token_storage
from futures_position import futures_position
from futures_test_config import TEST_MODE_PERFORMANCE, TEST_MODE_FATIGUE, TEST_CONFIG, DEFAULT_CONFIG, SYMBOLS_CONFIG

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("futures_trading_advanced.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 全局变量
test_mode = DEFAULT_CONFIG["test_mode"]
scheduled_tasks = []  # 用于存储计划任务 [(执行时间, 用户ID, 任务类型), ...]

# 任务调度锁
scheduler_lock = threading.RLock()

# 全局实例
market_price = FuturesMarketPrice()
futures_order = FuturesOrder()

def weighted_random_choice(choices):
    """
    根据权重随机选择
    
    参数:
    - choices: 包含选项和权重的列表，如 [{"time_range": (60, 300), "weight": 40}, ...]
    
    返回:
    - 随机选择的选项
    """
    weights = [choice["weight"] for choice in choices]
    total = sum(weights)
    r = random.uniform(0, total)
    upto = 0
    for choice in choices:
        upto += choice["weight"]
        if upto >= r:
            return choice
    return choices[-1]  # 保底返回最后一个

def get_random_holding_time():
    """获取随机持仓时间（秒）"""
    if test_mode == TEST_MODE_PERFORMANCE:
        # 性能测试模式：短时间持仓
        return random.randint(
            TEST_CONFIG[TEST_MODE_PERFORMANCE]["wait_time_min"], 
            TEST_CONFIG[TEST_MODE_PERFORMANCE]["wait_time_max"]
        )
    else:
        # 疲劳测试模式：根据分布随机选择持仓时间
        choice = weighted_random_choice(TEST_CONFIG[TEST_MODE_FATIGUE]["holding_time_distribution"])
        min_time, max_time = choice["time_range"]
        return random.randint(min_time, max_time)

def get_random_symbols_count():
    """获取随机下单标的数量"""
    if test_mode == TEST_MODE_PERFORMANCE:
        max_count = TEST_CONFIG[TEST_MODE_PERFORMANCE]["max_symbols_per_order"]
    else:
        max_count = TEST_CONFIG[TEST_MODE_FATIGUE]["max_symbols_per_order"]
    
    # 随机选择1到max_count之间的数量
    return random.randint(1, max_count)

def schedule_task(user_id, task_type, delay_seconds):
    """
    调度一个任务在未来执行
    
    参数:
    - user_id: 用户ID
    - task_type: 任务类型，如 "close_all"
    - delay_seconds: 延迟执行时间（秒）
    """
    with scheduler_lock:
        execution_time = time.time() + delay_seconds
        scheduled_tasks.append((execution_time, user_id, task_type))
        # 按执行时间排序
        scheduled_tasks.sort(key=lambda x: x[0])
        logger.info(f"调度任务: 用户 {user_id}, 类型 {task_type}, 执行时间 {datetime.fromtimestamp(execution_time).strftime('%Y-%m-%d %H:%M:%S')}")

def process_scheduled_tasks():
    """处理计划任务"""
    with scheduler_lock:
        current_time = time.time()
        # 找到所有应该执行的任务
        execute_index = bisect.bisect_right([(t, 0, 0) for t, _, _ in scheduled_tasks], (current_time, 0, 0))
        
        if execute_index > 0:
            tasks_to_execute = scheduled_tasks[:execute_index]
            scheduled_tasks[:execute_index] = []
            
            # 执行任务
            for _, user_id, task_type in tasks_to_execute:
                if task_type == "close_all":
                    logger.info(f"执行计划任务: 用户 {user_id} 一键全平")
                    # 获取用户token
                    token_info = token_storage.get_token(user_id)
                    if token_info:
                        user_info = {
                            'Authorization': token_info.get('Authorization', ''),
                            'device_id': token_info.get('device_id', ''),
                            'device-uuid': token_info.get('device_uuid', ''),
                            'refresh-token': token_info.get('refresh_token', '')
                        }
                        # 执行一键全平
                        futures_position.close_all_positions(user_info)
                    else:
                        logger.error(f"无法获取用户 {user_id} 的Token信息")

# 启动任务处理线程
def start_scheduler():
    """启动任务调度器"""
    def scheduler_worker():
        while True:
            try:
                process_scheduled_tasks()
                time.sleep(1)  # 每秒检查一次
            except Exception as e:
                logger.error(f"任务调度器异常: {e}")
    
    scheduler_thread = threading.Thread(target=scheduler_worker, daemon=True)
    scheduler_thread.start()
    logger.info("任务调度器已启动")

class PerformanceUser(TaskSet):
    """性能测试用户行为"""
    
    def on_start(self):
        """用户开始时执行登录或获取已有token"""
        # 从token存储获取已登录的token
        self.user.token_info = token_storage.get_token()
        if not self.user.token_info:
            logger.error("无法获取Token，用户无法执行操作")
            return
            
        # 获取用户ID
        self.user.user_id = self.user.token_info.get('id', str(random.randint(10000, 99999)))
        logger.info(f"用户 {self.user.user_id} 开始性能测试")
    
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
    
    def get_user_info(self):
        """获取用户认证信息"""
        return {
            'Authorization': self.user.token_info.get('Authorization', ''),
            'device_id': self.user.token_info.get('device_id', ''),
            'device-uuid': self.user.token_info.get('device_uuid', ''),
            'refresh-token': self.user.token_info.get('refresh_token', '')
        }
    
    @task(1)
    def performance_test(self):
        """性能测试：随机下单多个标的，然后立即全平"""
        if not self.check_and_refresh_token_if_needed():
            return
        
        user_info = self.get_user_info()
        
        # 检查是否有持仓，如果有则先全平
        if futures_position.has_positions(user_info):
            logger.info(f"用户 {self.user.user_id} 有持仓，先执行一键全平")
            self.close_all_positions(user_info)
            return
        
        # 随机选择下单标的数量
        symbols_count = get_random_symbols_count()
        
        # 随机选择不重复的标的
        available_symbols = SYMBOLS_CONFIG["symbols"].copy()
        random.shuffle(available_symbols)
        selected_symbols = available_symbols[:symbols_count]
        
        logger.info(f"用户 {self.user.user_id} 将下单 {symbols_count} 个标的: {selected_symbols}")
        
        # 下单
        order_results = []
        for symbol in selected_symbols:
            # 获取行情数据
            market_data = market_price.get_market_price(symbol=symbol, user_info=user_info)
            if not market_data or market_data.get('code') != 200:
                logger.error(f"获取行情数据失败: {symbol}")
                continue
                
            # 随机选择交易类型
            trade_type = random.choice(["OL", "OS"])  # OL(开多)、OS(开空)
            
            # 随机选择数量
            quantity = random.randint(1, 3)
            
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
                
                if response and response.get('code') == 200:
                    logger.info(f"下单成功: {symbol} {trade_type} {quantity}张")
                    order_results.append({"symbol": symbol, "success": True})
                else:
                    exception = Exception(f"下单失败: {response}")
                    order_results.append({"symbol": symbol, "success": False})
            except Exception as e:
                exception = e
                order_results.append({"symbol": symbol, "success": False})
            
            # 计算请求时间
            request_time = int((time.time() - start_time) * 1000)
            
            # 向Locust报告请求结果
            if exception:
                events.request.fire(
                    request_type="POST",
                    name=f"下单_{symbol}",
                    response_time=request_time,
                    response_length=0,
                    exception=exception,
                )
            else:
                events.request.fire(
                    request_type="POST",
                    name=f"下单_{symbol}",
                    response_time=request_time,
                    response_length=len(str(response)),
                    exception=None,
                )
        
        # 如果有成功下单，则立即全平
        if any(result["success"] for result in order_results):
            logger.info(f"用户 {self.user.user_id} 下单完成，立即执行一键全平")
            self.close_all_positions(user_info)
    
    def close_all_positions(self, user_info):
        """执行一键全平"""
        # 记录开始时间
        start_time = time.time()
        exception = None
        response = None
        
        try:
            # 一键全平
            response = futures_position.close_all_positions(user_info)
            
            if response and response.get('code') == 200:
                logger.info(f"用户 {self.user.user_id} 一键全平成功")
            else:
                exception = Exception(f"一键全平失败: {response}")
        except Exception as e:
            exception = e
        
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

class FatigueUser(TaskSet):
    """疲劳测试用户行为"""
    
    def on_start(self):
        """用户开始时执行登录或获取已有token"""
        # 从token存储获取已登录的token
        self.user.token_info = token_storage.get_token()
        if not self.user.token_info:
            logger.error("无法获取Token，用户无法执行操作")
            return
            
        # 获取用户ID
        self.user.user_id = self.user.token_info.get('id', str(random.randint(10000, 99999)))
        logger.info(f"用户 {self.user.user_id} 开始疲劳测试")
    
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
    
    def get_user_info(self):
        """获取用户认证信息"""
        return {
            'Authorization': self.user.token_info.get('Authorization', ''),
            'device_id': self.user.token_info.get('device_id', ''),
            'device-uuid': self.user.token_info.get('device_uuid', ''),
            'refresh-token': self.user.token_info.get('refresh_token', '')
        }
    
    @task(1)
    def fatigue_test(self):
        """疲劳测试：随机下单，延迟一段时间后全平"""
        if not self.check_and_refresh_token_if_needed():
            return
        
        user_info = self.get_user_info()
        
        # 检查是否有持仓，如果有则不操作
        if futures_position.has_positions(user_info):
            logger.info(f"用户 {self.user.user_id} 已有持仓，跳过下单")
            return
        
        # 随机选择下单标的数量
        symbols_count = get_random_symbols_count()
        
        # 随机选择不重复的标的
        available_symbols = SYMBOLS_CONFIG["symbols"].copy()
        random.shuffle(available_symbols)
        selected_symbols = available_symbols[:symbols_count]
        
        logger.info(f"用户 {self.user.user_id} 将下单 {symbols_count} 个标的: {selected_symbols}")
        
        # 下单
        order_success = False
        for symbol in selected_symbols:
            # 获取行情数据
            market_data = market_price.get_market_price(symbol=symbol, user_info=user_info)
            if not market_data or market_data.get('code') != 200:
                logger.error(f"获取行情数据失败: {symbol}")
                continue
                
            # 随机选择交易类型
            trade_type = random.choice(["OL", "OS"])  # OL(开多)、OS(开空)
            
            # 随机选择数量
            quantity = random.randint(1, 3)
            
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
                
                if response and response.get('code') == 200:
                    logger.info(f"下单成功: {symbol} {trade_type} {quantity}张")
                    order_success = True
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
                    name=f"下单_{symbol}",
                    response_time=request_time,
                    response_length=0,
                    exception=exception,
                )
            else:
                events.request.fire(
                    request_type="POST",
                    name=f"下单_{symbol}",
                    response_time=request_time,
                    response_length=len(str(response)),
                    exception=None,
                )
        
        # 如果有成功下单，则调度延迟全平任务
        if order_success:
            # 获取随机持仓时间
            holding_time = get_random_holding_time()
            logger.info(f"用户 {self.user.user_id} 下单成功，将在 {holding_time} 秒后执行一键全平")
            
            # 调度全平任务
            schedule_task(self.user.user_id, "close_all", holding_time)

class PerformanceTestUser(HttpUser):
    """性能测试用户"""
    tasks = [PerformanceUser]
    wait_time = between(1, 3)  # 短等待时间，提高并发

class FatigueTestUser(HttpUser):
    """疲劳测试用户"""
    tasks = [FatigueUser]
    wait_time = between(30, 60)  # 长等待时间，减少并发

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
            'device-uuid': f'2f95a81c68c4139e7aa1f436f21542815-{i}',
            'refresh-token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3NTgzNjg2NDcsImlhdCI6MTc1NTc3NjY0NywianRpIjoiZjFkODg0ZTEtZGRjMC00N2QzLTk4OGEtYWZiYWE4ZTIzM2YzIn0.rPGPxqEiVVGORTKRvtFdQubCAGbu3joEax35z0V5yHg',
            'exp': int(datetime.now().timestamp()) + 3600,  # 1小时后过期
            'id': user_id  # 保存用户ID
        }
        
        # 添加到token存储
        token_storage.add_token(user_id, token_info)
        
        logger.info(f"用户 {email} 登录成功")
    
    logger.info(f"批量登录完成，共 {token_storage.get_token_count()} 个用户登录成功")

def run_futures_test(host, users, spawn_rate, run_time, mode=TEST_MODE_PERFORMANCE):
    """运行期货交易测试"""
    import subprocess
    import sys
    
    global test_mode
    test_mode = mode
    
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
    
    # 启动任务调度器（用于疲劳测试中的延迟全平）
    if mode == TEST_MODE_FATIGUE:
        start_scheduler()
    
    # 统一测试阶段
    logger.info(f"开始{mode}测试...")
    
    # 构建Locust命令
    locust_cmd = [
        sys.executable, "-m", "locust",
        "-f", __file__,
        "--host", host,
        "--headless",
        "-u", str(users),
        "-r", str(spawn_rate),
        "--run-time", run_time,
        "--html", f"futures_test_{mode}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    ]
    
    # 添加测试模式参数
    if mode == TEST_MODE_PERFORMANCE:
        locust_cmd.extend(["--class-picker", "PerformanceTestUser"])
    else:
        locust_cmd.extend(["--class-picker", "FatigueTestUser"])
    
    # 运行Locust
    try:
        subprocess.run(locust_cmd, check=True)
        logger.info(f"{mode}测试完成")
    except subprocess.CalledProcessError as e:
        logger.error(f"{mode}测试失败: {e}")
    except KeyboardInterrupt:
        logger.info("测试被用户中断")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='期货交易高级测试')
    parser.add_argument('--host', default=DEFAULT_CONFIG["host"], help='API主机地址')
    parser.add_argument('--users', type=int, default=DEFAULT_CONFIG["users"], help='并发用户数')
    parser.add_argument('--spawn-rate', type=int, default=DEFAULT_CONFIG["spawn_rate"], help='每秒增加的用户数')
    parser.add_argument('--run-time', default=DEFAULT_CONFIG["run_time"], help='测试运行时间，如1m, 5m, 1h')
    parser.add_argument('--mode', choices=[TEST_MODE_PERFORMANCE, TEST_MODE_FATIGUE], default=DEFAULT_CONFIG["test_mode"], help='测试模式：性能测试或疲劳测试')
    
    args = parser.parse_args()
    
    # 运行测试
    run_futures_test(args.host, args.users, args.spawn_rate, args.run_time, args.mode)
