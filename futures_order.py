"""
期货下单工具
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
logger = get_module_logger("futures_order")



# 从src.config导入价格步长配置
from src.config import SYMBOL_CONFIG, get_symbol_config, get_symbols, get_default_symbol


class FuturesOrder:
    """期货下单工具"""
    
    def __init__(self):
        """
        初始化期货下单工具
        """
        # 从配置模块获取标的列表
        self.symbols = get_symbols()
        self.default_symbol = get_default_symbol()
        
        if not self.symbols:
            logger.warning("配置中未找到期货标的列表")
        else:
            logger.info(f"成功加载 {len(self.symbols)} 个期货标的")
        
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
                
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            # 设置默认值
            self.symbols = ["GC2512"]
            self.default_symbol = "GC2512"
    
    def place_order(self, user_info, market_data=None, symbol=None, 
                   trade_type=None, order_type="LMT", quantity=1, 
                   price=None, time_in_force="DAY", mode="OC", client_order_id=None):
        """
        下单
        
        参数:
        - user_info: 用户认证信息，包含token等
        - market_data: 行情数据，如果提供则从中获取价格
        - symbol: 期货标的，如果为None则使用默认标的或随机选择一个
        - trade_type: 交易类型
            OC模式: OL(开多)、OS(开空)、CL(平多)、CS(平空)
            BS模式: B(买入)、S(卖出)
        - order_type: 订单类型，LMT(限价单)或MKT(市价单)
        - quantity: 数量
        - price: 价格，如果为None且order_type为LMT，则从market_data获取
        - time_in_force: 有效期，DAY(当日有效)、GTC(撤单前有效)、IOC(立即成交否则撤销)、FOK(全部成交否则撤销)
        - mode: 模式，OC(开平仓模式)或BS(买卖模式)
        - client_order_id: 客户端订单ID，如果为None则自动生成
        
        返回:
        - 下单结果字典或None（如果请求失败）
        """
        # 验证交易模式和交易类型的匹配
        if mode == "OC" and trade_type not in ["OL", "OS", "CL", "CS"]:
            logger.error(f"开平仓模式下交易类型必须是OL、OS、CL或CS，当前为: {trade_type}")
            return None
        elif mode == "BS" and trade_type not in ["B", "S"]:
            logger.error(f"买卖模式下交易类型必须是B或S，当前为: {trade_type}")
            return None
            
        # 如果未指定交易类型，则根据模式设置默认值
        if not trade_type:
            if mode == "OC":
                trade_type = "OL"  # 默认开多
                logger.info(f"未指定交易类型，开平仓模式下默认使用OL(开多)")
            elif mode == "BS":
                trade_type = "B"  # 默认买入
                logger.info(f"未指定交易类型，买卖模式下默认使用B(买入)")
            else:
                logger.error(f"不支持的交易模式: {mode}")
                return None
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
        
        # 确定价格
        if order_type == "LMT" and price is None:
            if market_data and market_data.get('data', {}).get('lastPrice'):
                # 从行情数据获取最新价
                last_price = float(market_data['data']['lastPrice'])
                
                # 买入略低于最新价+1，卖出略高于最新价+1，确保订单成交
                # 根据标的获取合适的价格偏移量和步长
                # 使用已导入的SYMBOL_CONFIG
                symbol_cfg = SYMBOL_CONFIG.get(symbol, {"step": 0.1, "offset": 0.1})
                price_offset = symbol_cfg["offset"]
                price_step = symbol_cfg["step"]
                
                # 记录价格计算过程
                logger.info(f"价格计算 - 标的: {symbol}, 最新价: {last_price}, 价格偏移: {price_offset}, 步长: {price_step}")
                
                # 根据不同模式和交易类型确定价格
                if mode == "OC":
                    if trade_type in ["OL", "CS"]:  # 开多或平空(买入)
                        raw_price = last_price + 1  # 买入价格 = 行情价格+1
                    else:  # 开空或平多(卖出)
                        raw_price = last_price - 1  # 卖出价格 = 行情价格-1
                elif mode == "BS":
                    if trade_type == "B":  # 买入
                        raw_price = last_price + 1  # 买入价格 = 行情价格+1
                    else:  # 卖出
                        raw_price = last_price - 1  # 卖出价格 = 行情价格-1
                
                # 确保价格符合步长要求
                price = round(raw_price / price_step) * price_step
                logger.info(f"价格调整 - 原始价格: {raw_price}, 调整后价格: {price}")
                logger.info(f"从行情数据获取价格: {price} (最新价: {last_price})")
            else:
                logger.error("限价单需要指定价格或提供行情数据")
                return None
        
        # 生成客户端订单ID
        if not client_order_id:
            client_order_id = f"order_{int(time.time())}_{random.randint(1000, 9999)}"
        
        # 构建请求头
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': user_info.get('Authorization', ''),
            'byplatform': 'android',
            'device-id': user_info.get('device_id', ''),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': 'dev.gapi-futures-order.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh-token', ''),
            'sign': self._generate_sign(),
            'timestamp': str(int(time.time() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        # 构建请求体
        payload = {
            "symbol": symbol,
            "trade_type": trade_type,
            "order_type": order_type,
            "quantity": str(quantity),
            "mode": mode,
            "time_in_force": time_in_force
        }
        
        # 如果是限价单，添加价格
        if order_type == "LMT":
            payload["price"] = str(price)
        
        # 构建请求URL
        url = "http://192.168.110.81:9080/api/v1/order/create?lang=zh-cn&language=zh-cn"
        
        logger.info(f"下单请求: {symbol} {trade_type} {order_type} {quantity}个 价格:{price}")
        logger.info(f"请求URL: {url}")
        logger.info(f"请求体: {json.dumps(payload)}")
        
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
                logger.info(f"下单成功: {symbol} {trade_type} {order_type}")
                logger.debug(f"响应体: {json.dumps(result, ensure_ascii=False)}")
                
                # 记录订单信息
                if result.get('code') == 200:
                    data = result.get('data')
                    # 如果data是字符串，则直接作为订单ID
                    if isinstance(data, str):
                        order_id = data
                        logger.info(f"订单ID: {order_id}, 状态: 已提交")
                    # 如果data是字典，则尝试获取order_id字段
                    elif isinstance(data, dict):
                        order_id = data.get('order_id')
                        status = data.get('status')
                        logger.info(f"订单ID: {order_id}, 状态: {status}")
                    else:
                        logger.warning(f"未知的响应数据格式: {data}")
                
                return result
            else:
                logger.error(f"下单失败，状态码: {response.status_code}")
                logger.error(f"错误响应: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"下单异常: {e}")
            return None
    
    def cancel_order(self, user_info, order_id=None, symbol=None):
        """
        撤单
        
        参数:
        - user_info: 用户认证信息，包含token等
        - order_id: 订单ID
        - symbol: 期货标的
        
        返回:
        - 撤单结果字典或None（如果请求失败）
        """
        if not order_id:
            logger.error("未指定订单ID")
            return None
        
        if not symbol:
            if self.default_symbol:
                symbol = self.default_symbol
            else:
                logger.error("未指定期货标的且没有默认标的")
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
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh-token', ''),
            'sign': self._generate_sign(),
            'timestamp': str(int(time.time() * 1000)),
            'User-Agent': 'android(14)',
            'Content-Type': 'application/json; charset=UTF-8'
        }
        
        # 构建请求URL
        url = f"http://192.168.110.190:32035/futures/order/cancel?symbol={symbol}&orderId={order_id}"
        
        logger.info(f"撤单请求: {symbol} 订单ID: {order_id}")
        logger.info(f"请求URL: {url}")
        
        try:
            # 记录完整的请求信息
            logger.debug(f"请求头: {json.dumps(headers, ensure_ascii=False)}")
            
            response = requests.post(url, headers=headers, timeout=10)
            
            # 记录响应信息
            logger.debug(f"响应状态码: {response.status_code}")
            logger.debug(f"响应头: {json.dumps(dict(response.headers), ensure_ascii=False)}")
            
            # 特别记录X-Request头
            if 'X-Request' in response.headers:
                logger.info(f"X-Request: {response.headers['X-Request']}")
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"撤单成功: {symbol} 订单ID: {order_id}")
                logger.debug(f"响应体: {json.dumps(result, ensure_ascii=False)}")
                return result
            else:
                logger.error(f"撤单失败，状态码: {response.status_code}")
                logger.error(f"错误响应: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"撤单异常: {e}")
            return None
    
    def close_position(self, user_info, symbol=None, quantity=None, market_data=None):
        """
        平仓
        
        参数:
        - user_info: 用户认证信息，包含token等
        - symbol: 期货标的，如果为None则使用默认标的
        - quantity: 平仓数量，如果为None则全部平仓
        - market_data: 行情数据，如果提供则从中获取价格
        
        返回:
        - 平仓结果字典或None（如果请求失败）
        """
        if not symbol:
            if self.default_symbol:
                symbol = self.default_symbol
            else:
                logger.error("未指定期货标的且没有默认标的")
                return None
        
        if not user_info or not user_info.get('Authorization'):
            logger.error("缺少用户认证信息")
            return None
        
        # 先获取持仓信息
        position = self.get_position(user_info, symbol)
        if not position or position.get('code') != 200:
            logger.error(f"获取持仓信息失败，无法平仓")
            return None
        
        position_data = position.get('data', {})
        if not position_data:
            logger.info(f"没有持仓，无需平仓: {symbol}")
            return {"code": 200, "msg": "没有持仓，无需平仓"}
        
        # 获取持仓方向和数量
        long_qty = position_data.get('longQty', 0)
        short_qty = position_data.get('shortQty', 0)
        
        if long_qty > 0:
            # 平多仓
            close_qty = quantity if quantity and quantity <= long_qty else long_qty
            logger.info(f"平多仓: {symbol} 数量: {close_qty}")
            return self.place_order(
                user_info=user_info,
                market_data=market_data,
                symbol=symbol,
                trade_type="CL",  # 平多
                order_type="MKT",  # 市价单快速成交
                quantity=close_qty,
                time_in_force="DAY",
                mode="OC"
            )
        elif short_qty > 0:
            # 平空仓
            close_qty = quantity if quantity and quantity <= short_qty else short_qty
            logger.info(f"平空仓: {symbol} 数量: {close_qty}")
            return self.place_order(
                user_info=user_info,
                market_data=market_data,
                symbol=symbol,
                trade_type="CS",  # 平空
                order_type="MKT",  # 市价单快速成交
                quantity=close_qty,
                time_in_force="DAY",
                mode="OC"
            )
        else:
            logger.info(f"没有持仓，无需平仓: {symbol}")
            return {"code": 200, "msg": "没有持仓，无需平仓"}
    
    def get_position(self, user_info, symbol=None):
        """
        获取持仓信息
        
        参数:
        - user_info: 用户认证信息，包含token等
        - symbol: 期货标的，如果为None则获取所有持仓
        
        返回:
        - 持仓信息字典或None（如果请求失败）
        """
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
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh-token', ''),
            'sign': self._generate_sign(),
            'timestamp': str(int(time.time() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        # 构建请求URL
        url = "http://192.168.110.190:32035/futures/position"
        if symbol:
            url += f"?symbol={symbol}"
        
        logger.info(f"获取持仓信息: {symbol if symbol else '所有'}")
        logger.info(f"请求URL: {url}")
        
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
                logger.info(f"持仓信息获取成功")
                logger.debug(f"响应体: {json.dumps(result, ensure_ascii=False)}")
                
                # 记录持仓信息
                if result.get('code') == 200:
                    data = result.get('data', {})
                    if symbol:
                        long_qty = data.get('longQty', 0)
                        short_qty = data.get('shortQty', 0)
                        logger.info(f"持仓: {symbol} 多: {long_qty} 空: {short_qty}")
                    else:
                        positions = data.get('positions', [])
                        logger.info(f"共 {len(positions)} 个持仓")
                
                return result
            else:
                logger.error(f"获取持仓信息失败，状态码: {response.status_code}")
                logger.error(f"错误响应: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"获取持仓信息异常: {e}")
            return None
    
    def _generate_sign(self):
        """生成签名"""
        # 这里使用示例中的固定签名，实际应用中应该根据规则动态生成
        return f"{random.randint(1000000000, 9999999999):X}"
        
    def cancel_all_orders(self, user_info):
        """
        撤销全部订单
        
        参数:
        - user_info: 用户认证信息，包含token等
        
        返回:
        - 撤销结果字典或None（如果请求失败）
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
            'host': 'dev.gapi-futures-order.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh-token', ''),
            'sign': self._generate_sign(),
            'timestamp': str(int(time.time() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        # 构建请求体 - type=2表示撤销全部订单
        payload = {
            "type": 2,
            "order_id": ""
        }
        
        # 构建请求URL
        url = "http://192.168.110.81:9080/api/v1/order/cancelOrder?lang=zh-cn&language=zh-cn"
        
        logger.info("撤销全部订单")
        logger.info(f"请求URL: {url}")
        
        try:
            # 记录完整的请求信息
            logger.debug(f"请求头: {json.dumps(headers, ensure_ascii=False)}")
            logger.debug(f"请求体: {json.dumps(payload, ensure_ascii=False)}")
            
            response = requests.post(url, headers=headers, json=payload, timeout=10)
            
            # 记录响应信息
            logger.debug(f"响应状态码: {response.status_code}")
            headers_dict = dict(response.headers)
            logger.debug(f"响应头: {json.dumps(headers_dict, ensure_ascii=False)}")
            
            # 特别记录X-Request头
            if 'X-Request' in response.headers:
                logger.info(f"X-Request: {response.headers['X-Request']}")
            
            # 检查是否有其他可能的请求ID相关头
            request_id_headers = [h for h in headers_dict.keys() if 'request' in h.lower() or 'trace' in h.lower() or 'id' in h.lower()]
            if request_id_headers:
                logger.info(f"可能的请求ID相关头: {request_id_headers}")
                for h in request_id_headers:
                    logger.info(f"{h}: {headers_dict[h]}")
            
            if response.status_code == 200:
                result = response.json()
                logger.info("撤销全部订单请求成功")
                logger.debug(f"响应体: {json.dumps(result, ensure_ascii=False)}")
                
                if result.get('code') == 200:
                    if result.get('data') is True:
                        logger.info("撤销全部订单成功")
                    else:
                        logger.info(f"撤销全部订单API返回成功，但可能没有订单需要撤销: {result}")
                    return result
                else:
                    logger.error(f"撤销全部订单失败: {result.get('msg')}")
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
                    
                    # 记录完整响应体
                    logger.error(f"完整响应体: {response.text}")
                    
                    return result
            else:
                logger.error(f"撤销全部订单请求失败，状态码: {response.status_code}")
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
            logger.error(f"撤销全部订单异常: {e}")
            return None

def test_futures_order():
    """测试期货下单"""
    from futures_market_price import FuturesMarketPrice
    
    # 示例用户信息
    user_info = {
        'Authorization': 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhcmVhIjoiIiwiY3JlYXRlZF9hdCI6IiIsImRldmljZV9pZCI6NzM1NDUyNTQ0LCJlbWFpbCI6ImZ1dHVyZTA5NEB0ZW1sLm5ldCIsImV4cCI6MTc1ODM2ODY0NywiaWF0IjoxNzU1Nzc2NjQ3LCJpZCI6MjMxNDcxMTEsImlzX2lkZW50aXR5IjowLCJqdGkiOiIwMjIyYTZmYS0yY2FmLTRkODktOWI4ZS0wMmM5Y2QwNDhhMjIiLCJtb2JpbGUiOiIifQ.szR64kEog294yM9DuASKxUYwC9-45skoMCSSCPZgn-0',
        'device_id': '735452544',
        'device-uuid': '2f95a81c68c4139e7aa1f436f21542815-debug',
        'refresh-token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3NTgzNjg2NDcsImlhdCI6MTc1NTc3NjY0NywianRpIjoiZjFkODg0ZTEtZGRjMC00N2QzLTk4OGEtYWZiYWE4ZTIzM2YzIn0.rPGPxqEiVVGORTKRvtFdQubCAGbu3joEax35z0V5yHg'
    }
    
    # 初始化行情和下单工具
    market = FuturesMarketPrice()
    order = FuturesOrder()
    
    # 获取行情
    symbol = "GC2512"
    market_data = market.get_market_price(symbol=symbol, user_info=user_info)
    if not market_data:
        logger.error("获取行情失败，无法下单")
        return
    
    # 下单
    order_result = order.place_order(
        user_info=user_info,
        market_data=market_data,
        symbol=symbol,
        direction="BUY",
        order_type="LIMIT",
        quantity=1
    )
    
    if order_result and order_result.get('code') == 200:
        order_id = order_result.get('data', {}).get('orderId')
        logger.info(f"下单成功，订单ID: {order_id}")
        
        # 等待一段时间后撤单
        time.sleep(5)
        cancel_result = order.cancel_order(user_info=user_info, order_id=order_id, symbol=symbol)
        if cancel_result and cancel_result.get('code') == 200:
            logger.info(f"撤单成功")
        else:
            logger.error(f"撤单失败")
    else:
        logger.error(f"下单失败")
    
    # 获取持仓
    position_result = order.get_position(user_info=user_info, symbol=symbol)
    if position_result and position_result.get('code') == 200:
        logger.info(f"获取持仓成功")
        
        # 尝试平仓
        close_result = order.close_position(user_info=user_info, symbol=symbol, market_data=market_data)
        if close_result and close_result.get('code') == 200:
            logger.info(f"平仓成功或无需平仓")
        else:
            logger.error(f"平仓失败")
    else:
        logger.error(f"获取持仓失败")

if __name__ == "__main__":
    # 如果直接运行此脚本，执行测试
    test_futures_order()
