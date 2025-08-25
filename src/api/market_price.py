"""
期货行情价格获取工具
"""

import json
import time
import random
import logging
import requests
from typing import Dict, Any, Optional

# 配置日志
logger = logging.getLogger(__name__)

class FuturesMarketPrice:
    """期货行情价格获取工具"""
    
    def __init__(self, config_file="futures_symbols.json"):
        """
        初始化期货行情价格获取工具
        
        参数:
        - config_file: 配置文件路径，包含期货标的列表
        """
        self.config_file = config_file
        self.symbols = []
        self.default_symbol = ""
        self.load_config()
    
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
