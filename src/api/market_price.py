# -*- coding: utf-8 -*-
"""
期货行情价格API
"""

import time
import json
import logging
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)
import hashlib
import requests
from typing import Dict, Any, Optional

# 导入环境配置
from src.config.env_config import get_api_url, get_api_host

# 配置日志
logger = logging.getLogger(__name__)

class FuturesMarketPrice:
    """期货行情价格API"""
    
    def __init__(self):
        """初始化"""
        self.session = requests.Session()
    
    def _generate_sign(self) -> str:
        """
        生成签名
        
        返回:
        - 签名字符串
        """
        # 简单的签名生成方法，可以根据实际需求修改
        timestamp = int(time.time() * 1000)
        sign_str = f"timestamp={timestamp}&key=futures_test"
        return hashlib.md5(sign_str.encode()).hexdigest().upper()
    
    def get_market_price(self, symbol: str, user_info: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        获取期货行情价格
        
        参数:
        - symbol: 期货标的代码
        - user_info: 用户信息，包含token等
        
        返回:
        - 期货行情价格信息
        """
        # 构建请求头
        headers = {
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': user_info.get('Authorization', ''),
            'byplatform': 'android',
            'device-id': user_info.get('device_id', ''),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': get_api_host('market'),  # 使用环境配置中的host
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh-token', ''),
            'sign': self._generate_sign(),
            'timestamp': str(int(time.time() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        # 构建请求URL
        url = get_api_url('market', 'market_price', query_params={
            'symbol': symbol,
            'lang': 'zh-cn',
            'language': 'zh-cn'
        })
        
        logger.info(f"获取期货行情价格: {symbol}")
        logger.info(f"请求URL: {url}")
        logger.debug(f"用户信息: Authorization={user_info.get('Authorization', '')[:20]}..., device-id={user_info.get('device_id', '')}, device-uuid={user_info.get('device_uuid', '')}...")
        
        try:
            # 记录完整的请求信息
            logger.debug(f"请求头: {json.dumps(headers, ensure_ascii=False)}")
            
            # 发送请求
            response = self.session.get(url, headers=headers)
            
            # 检查响应状态码
            if response.status_code == 200:
                result = response.json()
                if result.get('code') == 200:
                    logger.info(f"获取期货行情价格成功: {symbol}")
                    logger.debug(f"响应: {json.dumps(result, ensure_ascii=False)}")
                    return result
                else:
                    logger.error(f"获取期货行情价格失败: {result}")
                    return None
            else:
                logger.error(f"获取期货行情价格请求失败: {response.status_code} {response.text}")
                return None
        except Exception as e:
            logger.error(f"获取期货行情价格异常: {e}")
            return None
    
    def get_last_price(self, symbol: str, user_info: Dict[str, Any]) -> Optional[float]:
        """
        获取期货最新价格
        
        参数:
        - symbol: 期货标的代码
        - user_info: 用户信息，包含token等
        
        返回:
        - 最新价格，如果获取失败则返回None
        """
        result = self.get_market_price(symbol, user_info)
        if result and result.get('code') == 200 and result.get('data'):
            last_price = result['data'].get('lastPrice')
            if last_price:
                logger.info(f"获取期货最新价格成功: {symbol} = {last_price}")
                return float(last_price)
        
        logger.error(f"获取期货最新价格失败: {symbol}")
        return None
