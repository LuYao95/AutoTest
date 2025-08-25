"""
期货交易用户任务
"""

import json
import time
import random
import logging
from typing import Dict, Any, Optional

from locust import TaskSet, task, events

# 配置日志
logger = logging.getLogger(__name__)

class BaseTaskSet(TaskSet):
    """所有任务集的基类"""
    
    def on_start(self):
        """用户开始时执行登录或获取已有token"""
        # 设置交易模式
        self.mode = getattr(self, 'mode', 'OC')  # 默认为开平仓模式
        
        # 从token存储获取已登录的token
        from src.utils.token_storage import token_storage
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
        from src.utils.token_manager import token_manager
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
        
        # 导入必要的模块
        from src.api.position import FuturesPosition
        from src.api.market_price import FuturesMarketPrice
        from src.api.order import FuturesOrder
        from src.core.trading_base import get_random_symbols_count, schedule_task
        from src.config.test_config import TEST_MODE_PERFORMANCE, TEST_CONFIG, SYMBOLS_CONFIG
        
        # 创建实例
        futures_position = FuturesPosition()
        market_price = FuturesMarketPrice()
        futures_order = FuturesOrder()
        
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
        # 导入必要的模块
        from src.api.position import FuturesPosition
        from src.api.order import FuturesOrder
        
        # 创建实例
        futures_position = FuturesPosition()
        futures_order = FuturesOrder()
        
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
        
        # 导入必要的模块
        from src.api.position import FuturesPosition
        from src.api.market_price import FuturesMarketPrice
        from src.api.order import FuturesOrder
        from src.core.trading_base import get_random_symbols_count, schedule_task
        from src.config.test_config import TEST_MODE_PERFORMANCE, TEST_CONFIG, SYMBOLS_CONFIG
        
        # 创建实例
        futures_position = FuturesPosition()
        market_price = FuturesMarketPrice()
        futures_order = FuturesOrder()
        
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
        # 导入必要的模块
        from src.api.position import FuturesPosition
        from src.api.order import FuturesOrder
        
        # 创建实例
        futures_position = FuturesPosition()
        futures_order = FuturesOrder()
        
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
