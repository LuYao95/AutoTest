"""
期货行情价格获取工具
"""

import json
import time
import random
import logging
import argparse
import requests
from typing import Dict, Any, List, Optional
from datetime import datetime

# 配置日志
# 使用统一日志配置
from src.utils.direct_logger import get_module_logger

# 导入标的列表配置
from src.config import get_symbols, get_default_symbol

# 获取日志记录器
logger = get_module_logger("futures_market_price")

class FuturesMarketPrice:
    """期货行情价格获取工具"""
    
    def __init__(self):
        """
        初始化期货行情价格获取工具
        """
        # 从配置模块获取标的列表
        self.symbols = get_symbols()
        self.default_symbol = get_default_symbol()
        
        if not self.symbols:
            logger.warning("配置中未找到期货标的列表")
        else:
            logger.info(f"成功加载 {len(self.symbols)} 个期货标的")
            logger.info(f"默认期货标的: {self.default_symbol}")
    
    def load_config(self):
        """加载配置文件"""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                self.symbols = config.get('symbols', [])
                self.default_symbol = config.get('default_symbol', '')
                
            if not self.symbols:
                logger.warning("配置文件中未找到期货标的列表")
            else:
                logger.info(f"成功加载 {len(self.symbols)} 个期货标的")
                logger.info(f"默认期货标的: {self.default_symbol}")
                
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            # 设置默认值
            self.symbols = ["GC2512"]
            self.default_symbol = "GC2512"
    
    def get_market_price(self, symbol=None, user_info=None):
        """
        获取期货行情价格
        
        参数:
        - symbol: 期货标的，如果为None则使用默认标的或随机选择一个
        - user_info: 用户认证信息，包含token等
        
        返回:
        - 行情价格数据字典或None（如果请求失败）
        """
        if not symbol:
            if self.default_symbol:
                symbol = self.default_symbol
            elif self.symbols:
                symbol = random.choice(self.symbols)
            else:
                logger.error("未指定期货标的且配置中没有可用标的")
                return None
        
        if not user_info or not user_info.get('Authorization'):
            logger.error("缺少用户认证信息")
            return None
        
        # 构建请求头
        headers = {
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': user_info.get('Authorization', ''),
            'byplatform': 'android',
            'device-id': user_info.get('device_id', ''),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': 'dev.gapi-futures-market.biya.in',  # 添加正确的host头
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh-token', ''),
            'sign': self._generate_sign(),
            'timestamp': str(int(time.time() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        # 构建请求URL
        url = f"http://192.168.110.190:32035/futures/marketPrice?symbol={symbol}&lang=zh-cn&language=zh-cn"
        
        logger.info(f"获取期货行情价格: {symbol}")
        logger.info(f"请求URL: {url}")
        logger.debug(f"用户信息: Authorization={user_info.get('Authorization', '')[:20]}..., device-id={user_info.get('device_id', '')}, device-uuid={user_info.get('device_uuid', '')}...")
        
        try:
            # 记录完整的请求信息
            logger.debug(f"请求头: {json.dumps(headers, ensure_ascii=False)}")
            
            response = requests.get(url, headers=headers, timeout=10)
            
            # 记录响应信息
            logger.debug(f"响应状态码: {response.status_code}")
            logger.debug(f"响应头: {json.dumps(dict(response.headers), ensure_ascii=False)}")
            
            # 特别记录X-Request头
            if 'X-Request' in response.headers:
                logger.info(f"X-Request: {response.headers['X-Request']}")
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"行情价格获取成功: {symbol}")
                logger.debug(f"响应体: {json.dumps(result, ensure_ascii=False)}")
                
                # 记录关键价格信息
                if result.get('code') == 200:
                    data = result.get('data', {})
                    last_price = data.get('lastPrice')
                    high_price = data.get('high')
                    low_price = data.get('low')
                    logger.info(f"最新价: {last_price}, 最高价: {high_price}, 最低价: {low_price}")
                
                return result
            else:
                logger.error(f"行情价格请求失败，状态码: {response.status_code}")
                logger.error(f"错误响应: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"获取行情价格异常: {e}")
            return None
    
    def _generate_sign(self):
        """生成签名"""
        # 这里使用示例中的固定签名，实际应用中应该根据规则动态生成
        return "8A7ABAFB4924F1F189B56947EA6E7363"
    
    def get_random_symbol(self):
        """获取随机期货标的"""
        if not self.symbols:
            return None
        return random.choice(self.symbols)

def test_market_price():
    """测试行情价格获取"""
    # 示例用户信息
    user_info = {
        'Authorization': 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhcmVhIjoiIiwiY3JlYXRlZF9hdCI6IiIsImRldmljZV9pZCI6NzM1NDUyNTQ0LCJlbWFpbCI6ImZ1dHVyZTA5NEB0ZW1sLm5ldCIsImV4cCI6MTc1ODM2ODY0NywiaWF0IjoxNzU1Nzc2NjQ3LCJpZCI6MjMxNDcxMTEsImlzX2lkZW50aXR5IjowLCJqdGkiOiIwMjIyYTZmYS0yY2FmLTRkODktOWI4ZS0wMmM5Y2QwNDhhMjIiLCJtb2JpbGUiOiIifQ.szR64kEog294yM9DuASKxUYwC9-45skoMCSSCPZgn-0',
        'device-id': '735452544',
        'device-uuid': '2f95a81c68c4139e7aa1f436f21542815-debug',
        'refresh-token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3NTgzNjg2NDcsImlhdCI6MTc1NTc3NjY0NywianRpIjoiZjFkODg0ZTEtZGRjMC00N2QzLTk4OGEtYWZiYWE4ZTIzM2YzIn0.rPGPxqEiVVGORTKRvtFdQubCAGbu3joEax35z0V5yHg'
    }
    
    market = FuturesMarketPrice()
    
    # 测试默认标的
    result = market.get_market_price(user_info=user_info)
    if result:
        logger.info(f"默认标的测试成功")
    
    # 测试指定标的
    symbol = "GC2512"
    result = market.get_market_price(symbol=symbol, user_info=user_info)
    if result:
        logger.info(f"指定标的测试成功: {symbol}")
    
    # 测试随机标的
    random_symbol = market.get_random_symbol()
    if random_symbol:
        result = market.get_market_price(symbol=random_symbol, user_info=user_info)
        if result:
            logger.info(f"随机标的测试成功: {random_symbol}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='获取期货行情价格')
    parser.add_argument('--symbol', help='期货标的，如果不指定则使用默认标的或随机选择')
    parser.add_argument('--config', default='futures_symbols.json', help='配置文件路径')
    
    args = parser.parse_args()
    
    # 如果直接运行此脚本，执行测试
    test_market_price()
