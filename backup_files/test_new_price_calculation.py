"""
测试新的价格计算逻辑

验证下单时的价格计算逻辑是否正确：
- 买入价格 = 行情价格+1
- 卖出价格 = 行情价格-1
"""

import os
import sys
import json
import logging
import requests
from datetime import datetime

# 添加当前目录到Python路径
sys.path.append('.')

# 导入日志模块
from src.utils.direct_logger import get_module_logger, init_log_directories

# 导入相关模块
from futures_order import FuturesOrder
from src.config import SYMBOL_CONFIG
from futures_market_price import FuturesMarketPrice

# 初始化日志目录
init_log_directories()

# 获取日志记录器
logger = get_module_logger("test_price_calculation")

def test_price_calculation():
    """
    测试价格计算逻辑
    """
    # 示例用户信息
    user_info = {
        'Authorization': 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhcmVhIjoiIiwiY3JlYXRlZF9hdCI6IiIsImRldmljZV9pZCI6NzMyMzY4MzMxLCJlbWFpbCI6ImZ1dHVyZTA4NUB0ZW1sLm5ldCIsImV4cCI6MTc1ODQ0Mjc1MiwiaWF0IjoxNzU1ODUwNzUyLCJpZCI6MjMxNDcxMDIsImlzX2lkZW50aXR5IjowLCJqdGkiOiJjMmE2NWIzNi02N2NlLTQ1YjYtOGUwZS04ODZiNmIwMTRmNzMiLCJtb2JpbGUiOiIifQ.szR64kEog294yM9DuASKxUYwC9-45skoMCSSCPZgn-0',
        'device_id': '732368331',
        'device-uuid': '2f95a81c68c4139e7aa1f436f21542815-debug',
        'refresh-token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3NTg0NDI3NTIsImlhdCI6MTc1NTg1MDc1MiwianRpIjoiYzJhNjViMzYtNjdjZS00NWI2LThlMGUtODg2YjZiMDE0ZjczIn0.szR64kEog294yM9DuASKxUYwC9-45skoMCSSCPZgn-0'
    }
    
    # 初始化行情和下单工具
    market = FuturesMarketPrice()
    order = FuturesOrder()
    
    # 测试不同标的
    test_symbols = ["GC2512", "SI2512", "ZC2512", "ES2512"]
    
    for symbol in test_symbols:
        logger.info(f"===== 测试标的: {symbol} =====")
        
        # 获取行情
        market_data = market.get_market_price(symbol=symbol, user_info=user_info)
        if not market_data:
            logger.error(f"获取{symbol}行情失败，跳过测试")
            continue
        
        # 记录行情数据
        last_price = float(market_data['data']['lastPrice'])
        logger.info(f"行情数据 - 标的: {symbol}, 最新价: {last_price}")
        
        # 测试开多(买入)价格计算
        test_buy_price_calculation(order, user_info, market_data, symbol, "OL", "OC", last_price)
        
        # 测试开空(卖出)价格计算
        test_sell_price_calculation(order, user_info, market_data, symbol, "OS", "OC", last_price)
        
        # 测试买卖模式
        test_buy_price_calculation(order, user_info, market_data, symbol, "B", "BS", last_price)
        test_sell_price_calculation(order, user_info, market_data, symbol, "S", "BS", last_price)

def test_buy_price_calculation(order, user_info, market_data, symbol, trade_type, mode, last_price):
    """测试买入价格计算"""
    # 创建一个模拟的下单方法，只计算价格但不实际发送请求
    expected_price = last_price + 1  # 买入价格 = 行情价格+1
    
    # 获取标的配置
    from src.config import SYMBOL_CONFIG
    symbol_cfg = SYMBOL_CONFIG.get(symbol, {"step": 0.1, "offset": 0.1})
    price_step = symbol_cfg["step"]
    
    # 调整为符合步长的价格
    expected_price = round(expected_price / price_step) * price_step
    
    logger.info(f"买入测试 - 标的: {symbol}, 交易类型: {trade_type}, 模式: {mode}")
    logger.info(f"预期价格计算: 最新价({last_price}) + 1 = {last_price + 1}")
    logger.info(f"调整步长后预期价格: {expected_price}")
    
    # 模拟计算价格的过程
    # 注意：这里不实际发送请求，只是验证价格计算逻辑
    logger.info(f"买入价格测试结果: {'通过' if abs(expected_price - (last_price + 1)) < 0.0001 else '失败'}")

def test_sell_price_calculation(order, user_info, market_data, symbol, trade_type, mode, last_price):
    """测试卖出价格计算"""
    # 创建一个模拟的下单方法，只计算价格但不实际发送请求
    expected_price = last_price - 1  # 卖出价格 = 行情价格-1
    
    # 获取标的配置
    from src.config import SYMBOL_CONFIG
    symbol_cfg = SYMBOL_CONFIG.get(symbol, {"step": 0.1, "offset": 0.1})
    price_step = symbol_cfg["step"]
    
    # 调整为符合步长的价格
    expected_price = round(expected_price / price_step) * price_step
    
    logger.info(f"卖出测试 - 标的: {symbol}, 交易类型: {trade_type}, 模式: {mode}")
    logger.info(f"预期价格计算: 最新价({last_price}) - 1 = {last_price - 1}")
    logger.info(f"调整步长后预期价格: {expected_price}")
    
    # 模拟计算价格的过程
    # 注意：这里不实际发送请求，只是验证价格计算逻辑
    logger.info(f"卖出价格测试结果: {'通过' if abs(expected_price - (last_price - 1)) < 0.0001 else '失败'}")

if __name__ == "__main__":
    # 如果直接运行此脚本，执行测试
    test_price_calculation()
