"""
测试新的价格计算逻辑

验证下单时的价格计算逻辑是否正确：获取到的价格数据+1后再放到请求体中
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
        'Authorization': 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhcmVhIjoiIiwiY3JlYXRlZF9hdCI6IiIsImRldmljZV9pZCI6NzMyMzY4MzMxLCJlbWFpbCI6ImZ1dHVyZTA4NUB0ZW1sLm5ldCIsImV4cCI6MTc1ODQ0Mjc1MiwiaWF0IjoxNzU1ODUwNzUyLCJpZCI6MjMxNDcxMDIsImlzX2lkZW50aXR5IjowLCJqdGkiOiJjMmE2NWIzNi02N2NlLTQ1YjYtOGUwZS04ODZiNmIwMTRmNzMiLCJtb2JpbGUiOiIifQ.0UAZWjEtha5CrpZavqU9Dj_HABzCNs4QqR-KOVUJ6qk',
        'device_id': '732368331',
        'device_uuid': '',
        'refresh-token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3NTg0NDI3NTIsImlhdCI6MTc1NTg1MDc1MiwianRpIjoiZjE4NGM1Y2ItZDJhNy00ZmFjLTg3NGItYzE4MjUyZWNlYTE5In0.JiHCYKNi2SMID_-dWCi61X1BrnZ4RGOG6IJYfXtgm0U'
    }
    
    # 初始化行情和下单工具
    market = FuturesMarketPrice()
    order = FuturesOrder()
    
    # 测试不同标的的价格计算
    test_symbols = ["GC2512", "SI2512", "RTY2512", "ZC2512"]
    
    for symbol in test_symbols:
        logger.info(f"测试标的: {symbol}")
        
        # 获取行情数据
        market_data = market.get_market_price(user_info=user_info, symbol=symbol)
        if not market_data or market_data.get('code') != 200:
            logger.error(f"获取行情数据失败: {symbol}")
            continue
        
        # 提取最新价
        last_price = float(market_data['data']['lastPrice'])
        logger.info(f"行情数据 - 标的: {symbol}, 最新价: {last_price}")
        
        # 测试开多(OL)价格计算
        test_price_calculation_for_trade_type(order, user_info, market_data, symbol, "OL", "OC", last_price)
        
        # 测试开空(OS)价格计算
        test_price_calculation_for_trade_type(order, user_info, market_data, symbol, "OS", "OC", last_price)
        
        # 测试买入(B)价格计算
        test_price_calculation_for_trade_type(order, user_info, market_data, symbol, "B", "BS", last_price)
        
        # 测试卖出(S)价格计算
        test_price_calculation_for_trade_type(order, user_info, market_data, symbol, "S", "BS", last_price)
        
        logger.info(f"标的 {symbol} 测试完成\n")

def test_price_calculation_for_trade_type(order, user_info, market_data, symbol, trade_type, mode, last_price):
    """
    测试特定交易类型的价格计算
    
    参数:
    - order: FuturesOrder实例
    - user_info: 用户信息
    - market_data: 行情数据
    - symbol: 标的代码
    - trade_type: 交易类型
    - mode: 交易模式
    - last_price: 最新价
    """
    # 获取标的配置
    from src.config import SYMBOL_CONFIG
    symbol_cfg = SYMBOL_CONFIG.get(symbol, {"step": 0.1, "offset": 0.1})
    price_offset = symbol_cfg["offset"]
    price_step = symbol_cfg["step"]
    
    # 计算预期价格
    if mode == "OC":
        if trade_type in ["OL", "CS"]:  # 开多或平空(买入)
            expected_raw_price = last_price - price_offset + 1
        else:  # 开空或平多(卖出)
            expected_raw_price = last_price + price_offset + 1
    elif mode == "BS":
        if trade_type == "B":  # 买入
            expected_raw_price = last_price - price_offset + 1
        else:  # 卖出
            expected_raw_price = last_price + price_offset + 1
    
    # 确保价格符合步长要求
    expected_price = round(expected_raw_price / price_step) * price_step
    
    logger.info(f"交易类型: {trade_type}, 模式: {mode}")
    logger.info(f"预期价格计算 - 最新价: {last_price}, 偏移量: {price_offset}, 步长: {price_step}")
    logger.info(f"预期原始价格: {expected_raw_price}, 预期调整后价格: {expected_price}")
    
    # 模拟下单，但不实际发送请求
    # 我们通过猴子补丁替换requests.post方法来捕获实际计算的价格
    original_post = requests.post
    
    try:
        captured_payload = None
        
        def mock_post(url, headers=None, json=None, timeout=None, **kwargs):
            nonlocal captured_payload
            captured_payload = json
            # 创建一个模拟的响应对象
            class MockResponse:
                def __init__(self):
                    self.status_code = 200
                    self.headers = {"X-Request-Id": "test-request-id"}
                
                def json(self):
                    return {"code": 200, "msg": "模拟成功", "data": "mock-order-id"}
            
            return MockResponse()
        
        # 替换requests.post方法
        requests.post = mock_post
        
        # 调用下单方法
        order.place_order(
            user_info=user_info,
            market_data=market_data,
            symbol=symbol,
            trade_type=trade_type,
            order_type="LMT",
            quantity=1,
            time_in_force="DAY",
            mode=mode
        )
        
        # 检查捕获的请求体
        if captured_payload:
            actual_price = float(captured_payload.get("price", 0))
            logger.info(f"实际计算价格: {actual_price}")
            
            # 验证价格计算是否正确
            if abs(actual_price - expected_price) < 0.0001:  # 考虑浮点数精度
                logger.info("✓ 价格计算正确")
            else:
                logger.error(f"✗ 价格计算错误! 预期: {expected_price}, 实际: {actual_price}")
        else:
            logger.error("未能捕获请求体")
    
    finally:
        # 恢复原始的requests.post方法
        requests.post = original_post

if __name__ == "__main__":
    logger.info("开始测试价格计算逻辑")
    test_price_calculation()
    logger.info("价格计算逻辑测试完成")
