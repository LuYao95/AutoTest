"""
高级期货交易性能测试 - 支持性能测试和疲劳测试两种模式
支持开平仓(OC)和买卖(BS)两种交易模式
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
import locust_logger
from futures_market_price import FuturesMarketPrice
from futures_order import FuturesOrder
from src.config import SYMBOL_CONFIG
from token_storage import token_storage
from token_manager import token_manager
from futures_position import futures_position
from futures_test_config import TEST_MODE_PERFORMANCE, TEST_MODE_FATIGUE, TEST_CONFIG, DEFAULT_CONFIG, SYMBOLS_CONFIG

# 配置日志
# 使用统一日志配置
from src.utils.direct_logger import get_module_logger

# 获取日志记录器
logger = get_module_logger("futures_trading_advanced")

# 初始化Locust事件日志记录器
locust_logger.init()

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
                        result = futures_position.close_all_positions(user_info)
                        
                        # 记录响应详细信息
                        if result:
                            logger.debug(f"一键全平响应: {json.dumps(result, ensure_ascii=False)}")
                    else:
                        logger.error(f"无法获取用户 {user_id} 的Token信息")

# 启动任务处理线程
def start_scheduler():
    """启动任务调度器"""
    def scheduler_worker():
        while True:
            try:
                process_scheduled_tasks()
                time.sleep(0.1)  # 每0.1秒检查一次，提高响应速度
            except Exception as e:
                logger.error(f"任务调度器异常: {e}")
    
    scheduler_thread = threading.Thread(target=scheduler_worker, daemon=True)
    scheduler_thread.start()
    logger.info("任务调度器已启动")

class BaseTaskSet(TaskSet):
    """所有任务集的基类"""
    
    def on_start(self):
        """用户开始时执行登录或获取已有token"""
        # 设置交易模式
        self.mode = getattr(self, 'mode', 'OC')  # 默认为开平仓模式
        
        # 从token存储获取已登录的token
        self.user.token_info = token_storage.get_token(mode=self.mode)
        if not self.user.token_info:
            logger.error(f"无法获取{self.mode}模式Token，用户无法执行操作")
            return
            
        # 获取用户ID
        self.user.user_id = self.user.token_info.get('id', str(random.randint(10000, 99999)))
        logger.info(f"{self.mode}模式用户 {self.user.user_id} 开始测试")
    
    def check_and_refresh_token_if_needed(self):
        """检查并在需要时刷新token"""
        if not hasattr(self.user, 'token_info') or not self.user.token_info:
            logger.error(f"{self.mode}模式用户没有Token信息")
            return False
            
        # 获取用户ID
        user_id = self.user.user_id
        
        # 使用token管理器检查并刷新token
        new_token_info = token_manager.check_and_refresh_token_if_needed(user_id, mode=self.mode)
        if new_token_info:
            # 更新用户token信息
            self.user.token_info = new_token_info
            return True
        else:
            logger.error(f"{self.mode}模式用户 {user_id} 的token无效或刷新失败")
            return False
    
    def get_user_info(self):
        """获取用户认证信息"""
        return {
            'Authorization': self.user.token_info.get('Authorization', ''),
            'device_id': self.user.token_info.get('device_id', ''),
            'device-uuid': self.user.token_info.get('device_uuid', ''),
            'refresh-token': self.user.token_info.get('refresh_token', '')
        }
    
    def get_random_trade_type(self):
        """获取随机交易类型，由子类实现"""
        raise NotImplementedError("子类必须实现get_random_trade_type方法")

class OCTaskSet(BaseTaskSet):
    """开平仓模式任务集基类"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.mode = "OC"
    
    def get_random_trade_type(self):
        """随机选择开多或开空"""
        return random.choice(["OL", "OS"])  # 开多、开空

class BSTaskSet(BaseTaskSet):
    """买卖模式任务集基类"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.mode = "BS"
    
    def get_random_trade_type(self):
        """随机选择买入或卖出"""
        return random.choice(["B", "S"])  # 买入、卖出

class OCPerformanceTaskSet(OCTaskSet):
    """开平仓模式性能测试任务集"""
    
    @task(1)
    def performance_test(self):
        """性能测试：随机下单多个标的，然后立即全平"""
        if not self.check_and_refresh_token_if_needed():
            return
        
        user_info = self.get_user_info()
        
        # 检查是否有持仓，如果有则先全平
        logger.debug(f"检查持仓: 用户 {self.user.user_id}")
        has_positions = futures_position.has_positions(user_info)
        logger.debug(f"持仓检查结果: {has_positions}")
        if has_positions:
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
            logger.debug(f"获取行情数据: 标的={symbol}")
            market_data = market_price.get_market_price(symbol=symbol, user_info=user_info)
            
            # 记录行情数据响应
            if market_data:
                logger.debug(f"行情数据响应: {json.dumps(market_data, ensure_ascii=False)}")
                
            if not market_data or market_data.get('code') != 200:
                logger.error(f"获取行情数据失败: {symbol}")
                continue
                
            # 随机选择交易类型
            trade_type = self.get_random_trade_type()
            
            # 随机选择数量
            quantity = random.randint(1, 3)
            
            # 记录开始时间
            start_time = time.time()
            exception = None
            response = None
            
            try:
                # 记录详细的请求参数
                logger.debug(f"下单请求参数: symbol={symbol}, trade_type={trade_type}, order_type=LMT, quantity={quantity}, time_in_force=DAY, mode={self.mode}")
                
                response = futures_order.place_order(
                    user_info=user_info,
                    market_data=market_data,
                    symbol=symbol,
                    trade_type=trade_type,
                    order_type="LMT",
                    quantity=quantity,
                    time_in_force="DAY",
                    mode=self.mode
                )
                
                # 记录详细的响应信息
                if response:
                    logger.debug(f"下单响应: {json.dumps(response, ensure_ascii=False)}")
                
                if response and response.get('code') == 200:
                    logger.info(f"下单成功: {symbol} {trade_type} {quantity}张")
                    order_results.append({"symbol": symbol, "success": True})
                else:
                    error_msg = f"下单失败: {response}"
                    exception = Exception(error_msg)
                    order_results.append({"symbol": symbol, "success": False})
                    
                    # 检查是否是资金不足错误
                    if response and response.get('code') == 60003 and ('资金不足' in str(response) or '冻结失败回滚' in str(response)):
                        logger.warning(f"检测到资金不足错误，将先撤销全部订单，然后执行一键全平操作")
                        
                        # 先撤销全部订单
                        cancel_result = futures_order.cancel_all_orders(user_info)
                        if cancel_result and cancel_result.get('code') == 200:
                            if cancel_result.get('data') is True:
                                logger.info(f"由于资金不足，成功撤销了全部订单")
                            else:
                                logger.info(f"由于资金不足调用撤销全部订单接口，但可能没有订单需要撤销")
                        else:
                            logger.warning(f"由于资金不足撤销全部订单失败: {cancel_result}")
                        
                        # 然后执行一键全平
                        close_result = futures_position.close_all_positions(user_info)
                        if close_result and close_result.get('code') == 200:
                            logger.info(f"由于资金不足，成功执行了一键全平")
                            # 添加一个标记来跳过当前循环中的其他标的
                            break
                        else:
                            logger.error(f"由于资金不足执行一键全平失败: {close_result}")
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
                    exception=exception
                )
            else:
                events.request.fire(
                    request_type="POST",
                    name=f"下单_{symbol}",
                    response_time=request_time,
                    response_length=len(str(response)) if response else 0
                )
        
        # 如果有成功下单，等待一段时间后执行一键全平
        if any(result["success"] for result in order_results):
            # 性能测试模式下，等待1秒后执行一键全平
            close_delay = TEST_CONFIG[TEST_MODE_PERFORMANCE]["wait_time_max"]
            logger.info(f"用户 {self.user.user_id} 下单完成，调度{close_delay}秒后执行一键全平")
            
            # 调度延迟全平任务，完全非阻塞
            schedule_task(self.user.user_id, "close_all", close_delay)
    
    def close_all_positions(self, user_info):
        """执行一键全平"""
        # 记录开始时间
        start_time = time.time()
        exception = None
        response = None
        
        try:
            # 一键全平
            logger.debug(f"执行一键全平: 用户 {self.user.user_id}")
            response = futures_position.close_all_positions(user_info)
            
            # 记录详细的响应信息
            if response:
                logger.debug(f"一键全平响应: {json.dumps(response, ensure_ascii=False)}")
            
            if response and response.get('code') == 200:
                logger.info(f"用户 {self.user.user_id} 一键全平成功")
                
                # 一键全平成功后，撤销全部订单
                logger.info(f"一键全平成功后，执行撤销全部订单")
                cancel_result = futures_order.cancel_all_orders(user_info)
                if cancel_result and cancel_result.get('code') == 200:
                    if cancel_result.get('data') is True:
                        logger.info(f"撤销全部订单成功")
                    else:
                        logger.info(f"调用撤销全部订单接口，但可能没有订单需要撤销")
                else:
                    logger.warning(f"撤销全部订单失败: {cancel_result}")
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
                exception=exception
            )
        else:
            events.request.fire(
                request_type="POST",
                name="一键全平",
                response_time=request_time,
                response_length=len(str(response)) if response else 0
            )

class BSPerformanceTaskSet(BSTaskSet):
    """买卖模式性能测试任务集"""
    
    @task(1)
    def performance_test(self):
        """性能测试：随机下单多个标的，然后立即全平"""
        if not self.check_and_refresh_token_if_needed():
            return
        
        user_info = self.get_user_info()
        
        # 检查是否有持仓，如果有则先全平
        logger.debug(f"检查持仓: 用户 {self.user.user_id}")
        has_positions = futures_position.has_positions(user_info)
        logger.debug(f"持仓检查结果: {has_positions}")
        if has_positions:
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
            logger.debug(f"获取行情数据: 标的={symbol}")
            market_data = market_price.get_market_price(symbol=symbol, user_info=user_info)
            
            # 记录行情数据响应
            if market_data:
                logger.debug(f"行情数据响应: {json.dumps(market_data, ensure_ascii=False)}")
                
            if not market_data or market_data.get('code') != 200:
                logger.error(f"获取行情数据失败: {symbol}")
                continue
                
            # 随机选择交易类型
            trade_type = self.get_random_trade_type()
            
            # 随机选择数量
            quantity = random.randint(1, 3)
            
            # 记录开始时间
            start_time = time.time()
            exception = None
            response = None
            
            try:
                # 记录详细的请求参数
                logger.debug(f"下单请求参数: symbol={symbol}, trade_type={trade_type}, order_type=LMT, quantity={quantity}, time_in_force=DAY, mode={self.mode}")
                
                response = futures_order.place_order(
                    user_info=user_info,
                    market_data=market_data,
                    symbol=symbol,
                    trade_type=trade_type,
                    order_type="LMT",
                    quantity=quantity,
                    time_in_force="DAY",
                    mode=self.mode
                )
                
                # 记录详细的响应信息
                if response:
                    logger.debug(f"下单响应: {json.dumps(response, ensure_ascii=False)}")
                
                if response and response.get('code') == 200:
                    logger.info(f"下单成功: {symbol} {trade_type} {quantity}张")
                    order_results.append({"symbol": symbol, "success": True})
                else:
                    error_msg = f"下单失败: {response}"
                    exception = Exception(error_msg)
                    order_results.append({"symbol": symbol, "success": False})
                    
                    # 检查是否是资金不足错误
                    if response and response.get('code') == 60003 and ('资金不足' in str(response) or '冻结失败回滚' in str(response)):
                        logger.warning(f"检测到资金不足错误，将先撤销全部订单，然后执行一键全平操作")
                        
                        # 先撤销全部订单
                        cancel_result = futures_order.cancel_all_orders(user_info)
                        if cancel_result and cancel_result.get('code') == 200:
                            if cancel_result.get('data') is True:
                                logger.info(f"由于资金不足，成功撤销了全部订单")
                            else:
                                logger.info(f"由于资金不足调用撤销全部订单接口，但可能没有订单需要撤销")
                        else:
                            logger.warning(f"由于资金不足撤销全部订单失败: {cancel_result}")
                        
                        # 然后执行一键全平
                        close_result = futures_position.close_all_positions(user_info)
                        if close_result and close_result.get('code') == 200:
                            logger.info(f"由于资金不足，成功执行了一键全平")
                            # 添加一个标记来跳过当前循环中的其他标的
                            break
                        else:
                            logger.error(f"由于资金不足执行一键全平失败: {close_result}")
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
                    exception=exception
                )
            else:
                events.request.fire(
                    request_type="POST",
                    name=f"下单_{symbol}",
                    response_time=request_time,
                    response_length=len(str(response)) if response else 0
                )
        
        # 如果有成功下单，等待一段时间后执行一键全平
        if any(result["success"] for result in order_results):
            # 性能测试模式下，等待1秒后执行一键全平
            close_delay = TEST_CONFIG[TEST_MODE_PERFORMANCE]["wait_time_max"]
            logger.info(f"用户 {self.user.user_id} 下单完成，调度{close_delay}秒后执行一键全平")
            
            # 调度延迟全平任务，完全非阻塞
            schedule_task(self.user.user_id, "close_all", close_delay)
    
    def close_all_positions(self, user_info):
        """执行一键全平"""
        # 记录开始时间
        start_time = time.time()
        exception = None
        response = None
        
        try:
            # 一键全平
            logger.debug(f"执行一键全平: 用户 {self.user.user_id}")
            response = futures_position.close_all_positions(user_info)
            
            # 记录详细的响应信息
            if response:
                logger.debug(f"一键全平响应: {json.dumps(response, ensure_ascii=False)}")
            
            if response and response.get('code') == 200:
                logger.info(f"用户 {self.user.user_id} 一键全平成功")
                
                # 一键全平成功后，撤销全部订单
                logger.info(f"一键全平成功后，执行撤销全部订单")
                cancel_result = futures_order.cancel_all_orders(user_info)
                if cancel_result and cancel_result.get('code') == 200:
                    if cancel_result.get('data') is True:
                        logger.info(f"撤销全部订单成功")
                    else:
                        logger.info(f"调用撤销全部订单接口，但可能没有订单需要撤销")
                else:
                    logger.warning(f"撤销全部订单失败: {cancel_result}")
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
                exception=exception
            )
        else:
            events.request.fire(
                request_type="POST",
                name="一键全平",
                response_time=request_time,
                response_length=len(str(response)) if response else 0
            )
    
    @task(1)
    def performance_test(self):
        """性能测试：随机下单多个标的，然后立即全平"""
        if not self.check_and_refresh_token_if_needed():
            return
        
        user_info = self.get_user_info()
        
        # 检查是否有持仓，如果有则先全平
        logger.debug(f"检查持仓: 用户 {self.user.user_id}")
        has_positions = futures_position.has_positions(user_info)
        logger.debug(f"持仓检查结果: {has_positions}")
        if has_positions:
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
            logger.debug(f"获取行情数据: 标的={symbol}")
            market_data = market_price.get_market_price(symbol=symbol, user_info=user_info)
            
            # 记录行情数据响应
            if market_data:
                logger.debug(f"行情数据响应: {json.dumps(market_data, ensure_ascii=False)}")
                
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
                # 记录详细的请求参数
                logger.debug(f"下单请求参数: symbol={symbol}, trade_type={trade_type}, order_type=LMT, quantity={quantity}, time_in_force=DAY, mode=OC")
                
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
                
                # 记录详细的响应信息
                if response:
                    logger.debug(f"下单响应: {json.dumps(response, ensure_ascii=False)}")
                
                if response and response.get('code') == 200:
                    logger.info(f"下单成功: {symbol} {trade_type} {quantity}张")
                    order_results.append({"symbol": symbol, "success": True})
                else:
                    error_msg = f"下单失败: {response}"
                    exception = Exception(error_msg)
                    order_results.append({"symbol": symbol, "success": False})
                    
                    # 检查是否是资金不足错误
                    if response and response.get('code') == 60003 and ('资金不足' in str(response) or '冻结失败回滚' in str(response)):
                        logger.warning(f"检测到资金不足错误，将先撤销全部订单，然后执行一键全平操作")
                        
                        # 先撤销全部订单
                        cancel_result = futures_order.cancel_all_orders(user_info)
                        if cancel_result and cancel_result.get('code') == 200:
                            if cancel_result.get('data') is True:
                                logger.info(f"由于资金不足，成功撤销了全部订单")
                            else:
                                logger.info(f"由于资金不足调用撤销全部订单接口，但可能没有订单需要撤销")
                        else:
                            logger.warning(f"由于资金不足撤销全部订单失败: {cancel_result}")
                        
                        # 然后执行一键全平
                        close_result = futures_position.close_all_positions(user_info)
                        if close_result and close_result.get('code') == 200:
                            logger.info(f"由于资金不足，成功执行了一键全平")
                            # 添加一个标记来跳过当前循环中的其他标的
                            break
                        else:
                            logger.error(f"由于资金不足执行一键全平失败: {close_result}")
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
        
        # 如果有成功下单，则调度一个延迟全平任务
        if any(result["success"] for result in order_results):
            # 获取配置的延迟时间
            close_delay = TEST_CONFIG[TEST_MODE_PERFORMANCE].get("close_delay", 1)
            logger.info(f"用户 {self.user.user_id} 下单完成，调度{close_delay}秒后执行一键全平")
            
            # 调度延迟全平任务，完全非阻塞
            schedule_task(self.user.user_id, "close_all", close_delay)
    
    def close_all_positions(self, user_info):
        """执行一键全平"""
        # 记录开始时间
        start_time = time.time()
        exception = None
        response = None
        
        try:
            # 一键全平
            logger.debug(f"执行一键全平: 用户 {self.user.user_id}")
            response = futures_position.close_all_positions(user_info)
            
            # 记录详细的响应信息
            if response:
                logger.debug(f"一键全平响应: {json.dumps(response, ensure_ascii=False)}")
            
            if response and response.get('code') == 200:
                logger.info(f"用户 {self.user.user_id} 一键全平成功")
                
                # 一键全平成功后，撤销全部订单
                logger.info(f"一键全平成功后，执行撤销全部订单")
                cancel_result = futures_order.cancel_all_orders(user_info)
                if cancel_result and cancel_result.get('code') == 200:
                    if cancel_result.get('data') is True:
                        logger.info(f"撤销全部订单成功")
                    else:
                        logger.info(f"调用撤销全部订单接口，但可能没有订单需要撤销")
                else:
                    logger.warning(f"撤销全部订单失败: {cancel_result}")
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

class OCFatigueTaskSet(OCTaskSet):
    """开平仓模式疲劳测试任务集"""
    
    @task(1)
    def fatigue_test(self):
        """疲劳测试：随机下单多个标的，然后随机等待一段时间后全平"""
        if not self.check_and_refresh_token_if_needed():
            return
        
        user_info = self.get_user_info()
        
        # 检查是否有持仓，如果有则先全平
        logger.debug(f"检查持仓: 用户 {self.user.user_id}")
        has_positions = futures_position.has_positions(user_info)
        logger.debug(f"持仓检查结果: {has_positions}")
        if has_positions:
            logger.info(f"用户 {self.user.user_id} 已有持仓，先执行一键全平")
            close_result = futures_position.close_all_positions(user_info)
            if close_result and close_result.get('code') == 200:
                logger.info(f"一键全平成功，等待3秒后继续下单")
                # 等待3秒确保全平操作完全完成
                time.sleep(3)
            else:
                logger.error(f"一键全平失败: {close_result}，跳过下单")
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
            logger.debug(f"获取行情数据: 标的={symbol}")
            market_data = market_price.get_market_price(symbol=symbol, user_info=user_info)
            
            # 记录行情数据响应
            if market_data:
                logger.debug(f"行情数据响应: {json.dumps(market_data, ensure_ascii=False)}")
                
            if not market_data or market_data.get('code') != 200:
                logger.error(f"获取行情数据失败: {symbol}")
                continue
                
            # 随机选择交易类型
            trade_type = self.get_random_trade_type()
            
            # 随机选择数量
            quantity = random.randint(1, 3)
            
            # 记录开始时间
            start_time = time.time()
            exception = None
            response = None
            
            try:
                # 记录详细的请求参数
                logger.debug(f"下单请求参数: symbol={symbol}, trade_type={trade_type}, order_type=LMT, quantity={quantity}, time_in_force=DAY, mode={self.mode}")
                
                response = futures_order.place_order(
                    user_info=user_info,
                    market_data=market_data,
                    symbol=symbol,
                    trade_type=trade_type,
                    order_type="LMT",
                    quantity=quantity,
                    time_in_force="DAY",
                    mode=self.mode
                )
                
                # 记录详细的响应信息
                if response:
                    logger.debug(f"下单响应: {json.dumps(response, ensure_ascii=False)}")
                
                if response and response.get('code') == 200:
                    logger.info(f"下单成功: {symbol} {trade_type} {quantity}张")
                    order_results.append({"symbol": symbol, "success": True})
                else:
                    error_msg = f"下单失败: {response}"
                    exception = Exception(error_msg)
                    order_results.append({"symbol": symbol, "success": False})
                    
                    # 检查是否是资金不足错误
                    if response and response.get('code') == 60003 and ('资金不足' in str(response) or '冻结失败回滚' in str(response)):
                        logger.warning(f"检测到资金不足错误，将先撤销全部订单，然后执行一键全平操作")
                        
                        # 先撤销全部订单
                        cancel_result = futures_order.cancel_all_orders(user_info)
                        if cancel_result and cancel_result.get('code') == 200:
                            if cancel_result.get('data') is True:
                                logger.info(f"由于资金不足，成功撤销了全部订单")
                            else:
                                logger.info(f"由于资金不足调用撤销全部订单接口，但可能没有订单需要撤销")
                        else:
                            logger.warning(f"由于资金不足撤销全部订单失败: {cancel_result}")
                        
                        # 然后执行一键全平
                        close_result = futures_position.close_all_positions(user_info)
                        if close_result and close_result.get('code') == 200:
                            logger.info(f"由于资金不足，成功执行了一键全平")
                            # 添加一个标记来跳过当前循环中的其他标的
                            break
                        else:
                            logger.error(f"由于资金不足执行一键全平失败: {close_result}")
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
                    exception=exception
                )
            else:
                events.request.fire(
                    request_type="POST",
                    name=f"下单_{symbol}",
                    response_time=request_time,
                    response_length=len(str(response)) if response else 0
                )
        
        # 如果有成功下单，等待一段时间后执行一键全平
        if any(result["success"] for result in order_results):
            # 疲劳测试模式下，随机等待时间后执行一键全平
            holding_time = get_random_holding_time()
            logger.info(f"用户 {self.user.user_id} 下单成功，将在 {holding_time} 秒后执行一键全平")
            
            # 调度全平任务
            schedule_task(self.user.user_id, "close_all", holding_time)
    
    def check_and_refresh_token_if_needed(self):
        """检查并在需要时刷新token"""
        if not hasattr(self.user, 'token_info') or not self.user.token_info:
            logger.error("用户没有Token信息")
            return False
            
        # 获取用户ID
        user_id = self.user.user_id
        
        # 使用token管理器检查并刷新token
        new_token_info = token_manager.check_and_refresh_token_if_needed(user_id)
        if new_token_info:
            # 更新用户token信息
            self.user.token_info = new_token_info
            return True
        else:
            logger.error(f"用户 {user_id} 的token无效或刷新失败")
            return False
    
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
        
        # 检查是否有持仓，如果有则先执行一键全平
        logger.debug(f"检查持仓: 用户 {self.user.user_id}")
        has_positions = futures_position.has_positions(user_info)
        logger.debug(f"持仓检查结果: {has_positions}")
        if has_positions:
            logger.info(f"用户 {self.user.user_id} 已有持仓，先执行一键全平")
            close_result = futures_position.close_all_positions(user_info)
            if close_result and close_result.get('code') == 200:
                logger.info(f"一键全平成功，等待3秒后继续下单")
                # 等待3秒确保全平操作完全完成
                time.sleep(3)
            else:
                logger.error(f"一键全平失败: {close_result}，跳过下单")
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
            logger.debug(f"获取行情数据: 标的={symbol}")
            market_data = market_price.get_market_price(symbol=symbol, user_info=user_info)
            
            # 记录行情数据响应
            if market_data:
                logger.debug(f"行情数据响应: {json.dumps(market_data, ensure_ascii=False)}")
                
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
                # 记录详细的请求参数
                logger.debug(f"下单请求参数: symbol={symbol}, trade_type={trade_type}, order_type=LMT, quantity={quantity}, time_in_force=DAY, mode=OC")
                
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
                
                # 记录详细的响应信息
                if response:
                    logger.debug(f"下单响应: {json.dumps(response, ensure_ascii=False)}")
                
                if response and response.get('code') == 200:
                    logger.info(f"下单成功: {symbol} {trade_type} {quantity}张")
                    order_success = True
                else:
                    error_msg = f"下单失败: {response}"
                    exception = Exception(error_msg)
                    
                    # 检查是否是资金不足错误
                    if response and response.get('code') == 60003 and ('资金不足' in str(response) or '冻结失败回滚' in str(response)):
                        logger.warning(f"检测到资金不足错误，将执行一键全平操作")
                        # 执行一键全平
                        close_result = futures_position.close_all_positions(user_info)
                        if close_result and close_result.get('code') == 200:
                            logger.info(f"由于资金不足，成功执行了一键全平")
                            # 添加一个标记来跳过当前循环中的其他标的
                            break
                        else:
                            logger.error(f"由于资金不足执行一键全平失败: {close_result}")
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

# 开平仓模式用户类
class OCPerformanceUser(HttpUser):
    """开平仓模式性能测试用户"""
    tasks = [OCPerformanceTaskSet]
    wait_time = between(1, 3)  # 短等待时间，提高并发

class OCFatigueUser(HttpUser):
    """开平仓模式疲劳测试用户"""
    tasks = [OCFatigueTaskSet]
    wait_time = between(30, 60)  # 长等待时间，减少并发

# 买卖模式用户类
class BSPerformanceUser(HttpUser):
    """买卖模式性能测试用户"""
    tasks = [BSPerformanceTaskSet]
    wait_time = between(1, 3)  # 短等待时间，提高并发

class BSFatigueTaskSet(BSTaskSet):
    """买卖模式疲劳测试任务集"""
    
    @task(1)
    def fatigue_test(self):
        """疲劳测试：随机下单多个标的，然后随机等待一段时间后全平"""
        if not self.check_and_refresh_token_if_needed():
            return
        
        user_info = self.get_user_info()
        
        # 检查是否有持仓，如果有则先全平
        logger.debug(f"检查持仓: 用户 {self.user.user_id}")
        has_positions = futures_position.has_positions(user_info)
        logger.debug(f"持仓检查结果: {has_positions}")
        if has_positions:
            logger.info(f"用户 {self.user.user_id} 已有持仓，先执行一键全平")
            close_result = futures_position.close_all_positions(user_info)
            if close_result and close_result.get('code') == 200:
                logger.info(f"一键全平成功，等待3秒后继续下单")
                # 等待3秒确保全平操作完全完成
                time.sleep(3)
            else:
                logger.error(f"一键全平失败: {close_result}，跳过下单")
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
            logger.debug(f"获取行情数据: 标的={symbol}")
            market_data = market_price.get_market_price(symbol=symbol, user_info=user_info)
            
            # 记录行情数据响应
            if market_data:
                logger.debug(f"行情数据响应: {json.dumps(market_data, ensure_ascii=False)}")
                
            if not market_data or market_data.get('code') != 200:
                logger.error(f"获取行情数据失败: {symbol}")
                continue
                
            # 随机选择交易类型
            trade_type = self.get_random_trade_type()
            
            # 随机选择数量
            quantity = random.randint(1, 3)
            
            # 记录开始时间
            start_time = time.time()
            exception = None
            response = None
            
            try:
                # 记录详细的请求参数
                logger.debug(f"下单请求参数: symbol={symbol}, trade_type={trade_type}, order_type=LMT, quantity={quantity}, time_in_force=DAY, mode={self.mode}")
                
                response = futures_order.place_order(
                    user_info=user_info,
                    market_data=market_data,
                    symbol=symbol,
                    trade_type=trade_type,
                    order_type="LMT",
                    quantity=quantity,
                    time_in_force="DAY",
                    mode=self.mode
                )
                
                # 记录详细的响应信息
                if response:
                    logger.debug(f"下单响应: {json.dumps(response, ensure_ascii=False)}")
                
                if response and response.get('code') == 200:
                    logger.info(f"下单成功: {symbol} {trade_type} {quantity}张")
                    order_results.append({"symbol": symbol, "success": True})
                else:
                    error_msg = f"下单失败: {response}"
                    exception = Exception(error_msg)
                    order_results.append({"symbol": symbol, "success": False})
                    
                    # 检查是否是资金不足错误
                    if response and response.get('code') == 60003 and ('资金不足' in str(response) or '冻结失败回滚' in str(response)):
                        logger.warning(f"检测到资金不足错误，将先撤销全部订单，然后执行一键全平操作")
                        
                        # 先撤销全部订单
                        cancel_result = futures_order.cancel_all_orders(user_info)
                        if cancel_result and cancel_result.get('code') == 200:
                            if cancel_result.get('data') is True:
                                logger.info(f"由于资金不足，成功撤销了全部订单")
                            else:
                                logger.info(f"由于资金不足调用撤销全部订单接口，但可能没有订单需要撤销")
                        else:
                            logger.warning(f"由于资金不足撤销全部订单失败: {cancel_result}")
                        
                        # 然后执行一键全平
                        close_result = futures_position.close_all_positions(user_info)
                        if close_result and close_result.get('code') == 200:
                            logger.info(f"由于资金不足，成功执行了一键全平")
                            # 添加一个标记来跳过当前循环中的其他标的
                            break
                        else:
                            logger.error(f"由于资金不足执行一键全平失败: {close_result}")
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
                    exception=exception
                )
            else:
                events.request.fire(
                    request_type="POST",
                    name=f"下单_{symbol}",
                    response_time=request_time,
                    response_length=len(str(response)) if response else 0
                )
        
        # 如果有成功下单，等待一段时间后执行一键全平
        if any(result["success"] for result in order_results):
            # 疲劳测试模式下，随机等待时间后执行一键全平
            holding_time = get_random_holding_time()
            logger.info(f"用户 {self.user.user_id} 下单成功，将在 {holding_time} 秒后执行一键全平")
            
            # 调度全平任务
            schedule_task(self.user.user_id, "close_all", holding_time)

class BSFatigueUser(HttpUser):
    """买卖模式疲劳测试用户"""
    tasks = [BSFatigueTaskSet]
    wait_time = between(30, 60)  # 长等待时间，减少并发

# 兼容旧版本
class PerformanceTestUser(OCPerformanceUser):
    """兼容旧版本的性能测试用户"""
    pass

class FatigueTestUser(OCFatigueUser):
    """兼容旧版本的疲劳测试用户"""
    pass

def login_users(user_credentials):
    """批量登录用户"""
    logger.info(f"开始批量登录 {len(user_credentials)} 个用户")
    
    # 使用token管理器进行批量登录
    success_count = token_manager.batch_login_users(user_credentials)
    
    logger.info(f"批量登录完成，共 {success_count} 个用户登录成功")

def run_futures_test(host, users, spawn_rate, run_time, mode=TEST_MODE_PERFORMANCE,
                 oc_users_ratio=0.5, oc_credentials_file="oc_user_credentials.json",
                 bs_credentials_file="bs_user_credentials.json", symbols_file="futures_symbols.json"):
    """运行期货交易测试"""
    import subprocess
    import sys
    
    global test_mode
    test_mode = mode
    
    # 计算开平仓和买卖模式用户数量
    oc_users = int(users * oc_users_ratio)
    bs_users = users - oc_users
    
    # 加载开平仓模式用户凭证
    oc_credentials = []
    try:
        with open(oc_credentials_file, "r") as f:
            oc_credentials = json.load(f)
    except FileNotFoundError:
        logger.warning(f"未找到开平仓模式用户凭证文件 {oc_credentials_file}")
        oc_credentials = []
    
    # 加载买卖模式用户凭证
    bs_credentials = []
    try:
        with open(bs_credentials_file, "r") as f:
            bs_credentials = json.load(f)
    except FileNotFoundError:
        logger.warning(f"未找到买卖模式用户凭证文件 {bs_credentials_file}")
        bs_credentials = []
    
    # 批量登录阶段
    logger.info("开始批量用户登录...")
    oc_success, bs_success = token_manager.batch_login_users(oc_credentials_file, bs_credentials_file)
    logger.info(f"批量登录完成，共登录 {oc_success + bs_success} 个用户 (开平仓: {oc_success}, 买卖: {bs_success})")
    
    # 启动任务调度器（用于所有测试模式中的延迟操作）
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
