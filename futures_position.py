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
# 使用统一日志配置
from src.utils.direct_logger import get_module_logger

# 获取日志记录器
logger = get_module_logger("futures_position")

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
            # 记录完整的请求信息
            logger.debug(f"请求头: {json.dumps(headers, ensure_ascii=False)}")
            logger.debug(f"请求体: {json.dumps(payload, ensure_ascii=False)}")
            
            response = requests.post(url, headers=headers, json=payload, timeout=10)
            
            # 记录响应信息
            logger.debug(f"响应状态码: {response.status_code}")
            logger.debug(f"响应头: {json.dumps(dict(response.headers), ensure_ascii=False)}")
            
            # 特别记录X-Request头
            if 'X-Request' in response.headers:
                logger.info(f"X-Request: {response.headers['X-Request']}")
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"获取持仓列表成功")
                logger.debug(f"响应体: {json.dumps(result, ensure_ascii=False)}")
                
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
            # 记录完整的请求信息
            logger.debug(f"请求头: {json.dumps(headers, ensure_ascii=False)}")
            logger.debug(f"请求体: {json.dumps(payload, ensure_ascii=False)}")
            
            response = requests.post(url, headers=headers, json=payload, timeout=10)
            
            # 记录响应信息
            logger.debug(f"响应状态码: {response.status_code}")
            logger.debug(f"响应头: {json.dumps(dict(response.headers), ensure_ascii=False)}")
            
            # 特别记录X-Request头
            if 'X-Request' in response.headers:
                logger.info(f"X-Request: {response.headers['X-Request']}")
            
            if response.status_code == 200:
                result = response.json()
                logger.info("一键全平请求成功")
                logger.debug(f"响应体: {json.dumps(result, ensure_ascii=False)}")
                
                if result.get('code') == 200:
                    logger.info("一键全平执行成功")
                else:
                    # 记录失败时的完整响应信息
                    logger.error(f"一键全平执行失败: {result.get('msg')}")
                    logger.error(f"失败详情: {json.dumps(result, ensure_ascii=False)}")
                    
                    # 记录完整请求和响应信息，便于调试
                    logger.error(f"请求URL: {url}")
                    logger.error(f"请求头: {json.dumps(headers, ensure_ascii=False)}")
                    logger.error(f"请求体: {json.dumps(payload, ensure_ascii=False)}")
                    logger.error(f"响应状态码: {response.status_code}")
                    logger.error(f"完整响应头: {json.dumps(dict(response.headers), ensure_ascii=False)}")
                    
                    # 再次检查并记录X-Request头
                    if 'X-Request' in response.headers:
                        logger.error(f"X-Request-ID: {response.headers['X-Request']}")
                    else:
                        logger.error("响应中没有X-Request头信息")
                        
                    # 检查是否有其他可能的请求ID相关头
                    headers_dict = dict(response.headers)
                    request_id_headers = [h for h in headers_dict.keys() if 'request' in h.lower() or 'trace' in h.lower() or 'id' in h.lower()]
                    if request_id_headers:
                        logger.error(f"可能的请求ID相关头: {request_id_headers}")
                        for h in request_id_headers:
                            logger.error(f"{h}: {headers_dict[h]}")
                    
                    # 记录完整响应体
                    logger.error(f"完整响应体: {response.text}")
                
                return result
            else:
                logger.error(f"一键全平请求失败，状态码: {response.status_code}")
                logger.error(f"错误响应: {response.text}")
                
                # 记录完整请求和响应信息，便于调试
                logger.error(f"请求URL: {url}")
                logger.error(f"请求头: {json.dumps(headers, ensure_ascii=False)}")
                logger.error(f"请求体: {json.dumps(payload, ensure_ascii=False)}")
                logger.error(f"响应状态码: {response.status_code}")
                logger.error(f"完整响应头: {json.dumps(dict(response.headers), ensure_ascii=False)}")
                
                # 检查是否有X-Request头或其他请求ID相关头
                headers_dict = dict(response.headers)
                if 'X-Request' in headers_dict:
                    logger.error(f"X-Request-ID: {headers_dict['X-Request']}")
                
                request_id_headers = [h for h in headers_dict.keys() if 'request' in h.lower() or 'trace' in h.lower() or 'id' in h.lower()]
                if request_id_headers:
                    logger.error(f"可能的请求ID相关头: {request_id_headers}")
                    for h in request_id_headers:
                        logger.error(f"{h}: {headers_dict[h]}")
                        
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
        
        # 详细记录position_list的内容，帮助调试
        logger.debug(f"持仓列表响应: {json.dumps(position_list, ensure_ascii=False) if position_list else 'None'}")
        
        if not position_list:
            logger.error(f"获取持仓列表失败: 响应为空")
            # 如果获取失败，假设有持仓，避免错误下单
            return True
            
        if position_list.get('code') != 200:
            logger.error(f"获取持仓列表失败: 错误码 {position_list.get('code')}, 错误信息: {position_list.get('msg')}")
            # 如果获取失败，假设有持仓，避免错误下单
            return True
        
        # 直接检查data字段是否为空列表
        data = position_list.get('data', [])
        logger.debug(f"持仓数据: {json.dumps(data, ensure_ascii=False)}")
        
        # 如果data是列表且长度大于0，说明有持仓
        if isinstance(data, list) and len(data) > 0:
            logger.info(f"用户有 {len(data)} 个持仓")
            return True
        
        logger.info("用户没有持仓")
        return False
    
    def _generate_sign(self):
        """生成签名"""
        # 这里使用示例中的固定签名，实际应用中应该根据规则动态生成
        return f"{random.randint(1000000000, 9999999999):X}"

# 全局实例
futures_position = FuturesPosition()