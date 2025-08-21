"""
期货持仓管理工具
"""

import json
import time
import random
import logging
import requests
from typing import Dict, Any, List, Optional
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("futures_position.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class FuturesPosition:
    """期货持仓管理工具"""
    
    def __init__(self):
        """初始化期货持仓管理工具"""
        pass
    
    def get_position_list(self, user_info, page=1, category="current", page_size=500):
        """
        获取持仓列表
        
        参数:
        - user_info: 用户认证信息，包含token等
        - page: 页码
        - category: 分类，current表示当前持仓
        - page_size: 每页数量
        
        返回:
        - 持仓列表字典或None（如果请求失败）
        """
        if not user_info or not user_info.get('Authorization'):
            logger.error("缺少用户认证信息")
            return None
        
        # 构建请求头
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': user_info.get('Authorization', ''),
            'byplatform': 'android',
            'device-id': user_info.get('device_id', ''),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': 'dev.gapi-futures-contract.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh_token', ''),
            'sign': self._generate_sign(),
            'timestamp': str(int(time.time() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        # 构建请求体
        payload = {
            "page": page,
            "category": category,
            "page_size": page_size
        }
        
        # 构建请求URL
        url = "http://192.168.110.81:9080/api/v1/futures-contract/asset/get-position-list?lang=zh-cn&language=zh-cn"
        
        logger.info(f"获取持仓列表: 页码={page}, 分类={category}")
        logger.info(f"请求URL: {url}")
        
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"获取持仓列表成功")
                
                # 记录持仓信息
                if result.get('code') == 200:
                    data = result.get('data', [])
                    logger.info(f"持仓数量: {len(data)}")
                    
                    # 记录持仓详情
                    for position in data:
                        symbol = position.get('symbol')
                        p_side = position.get('p_side')  # LONG多仓，SHORT空仓
                        qty = position.get('qty')
                        logger.info(f"持仓: {symbol} {p_side} {qty}张")
                
                return result
            else:
                logger.error(f"获取持仓列表失败，状态码: {response.status_code}")
                logger.error(f"错误响应: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"获取持仓列表异常: {e}")
            return None
    
    def close_all_positions(self, user_info):
        """
        一键全平（强平所有持仓）
        
        参数:
        - user_info: 用户认证信息，包含token等
        
        返回:
        - 全平结果字典或None（如果请求失败）
        """
        if not user_info or not user_info.get('Authorization'):
            logger.error("缺少用户认证信息")
            return None
        
        # 构建请求头
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': user_info.get('Authorization', ''),
            'byplatform': 'android',
            'device-id': user_info.get('device_id', ''),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': 'dev.gapi-futures-contract.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh_token', ''),
            'sign': self._generate_sign(),
            'timestamp': str(int(time.time() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        # 构建请求体 - 一键全平接口只需要空的JSON对象
        payload = {}
        
        # 构建一键全平请求URL
        url = "http://192.168.110.81:9080/api/v1/futures-contract/asset/close-position-all?lang=zh-cn&language=zh-cn"
        
        logger.info("执行一键全平")
        logger.info(f"请求URL: {url}")
        
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                logger.info("一键全平请求成功")
                
                if result.get('code') == 200:
                    logger.info("一键全平执行成功")
                else:
                    logger.error(f"一键全平执行失败: {result.get('msg')}")
                
                return result
            else:
                logger.error(f"一键全平请求失败，状态码: {response.status_code}")
                logger.error(f"错误响应: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"一键全平异常: {e}")
            return None
    
    def has_positions(self, user_info):
        """
        检查用户是否有持仓
        
        参数:
        - user_info: 用户认证信息，包含token等
        
        返回:
        - True: 有持仓
        - False: 没有持仓
        """
        position_list = self.get_position_list(user_info)
        if not position_list or position_list.get('code') != 200:
            logger.error(f"获取持仓列表失败")
            # 如果获取失败，假设有持仓，避免错误下单
            return True
        
        # 直接检查data字段是否为空列表
        data = position_list.get('data', [])
        
        # 如果data是列表且长度大于0，说明有持仓
        if isinstance(data, list) and len(data) > 0:
            return True
        
        return False
    
    def _generate_sign(self):
        """生成签名"""
        # 这里使用示例中的固定签名，实际应用中应该根据规则动态生成
        return f"{random.randint(1000000000, 9999999999):X}"

# 全局实例
futures_position = FuturesPosition()