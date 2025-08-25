# -*- coding: utf-8 -*-
from flask import Flask, jsonify, request
from flask_cors import CORS
import logging
import traceback
import requests
import json
from datetime import datetime, timedelta
import pytz
import time # Added for time.time()
import redis

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)
# 已由logger_config导入
# logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Token管理器 - 全局变量
token_manager = {
    'user_info': None,
    'last_login_time': None,
    'is_initialized': False
}

def get_or_refresh_token():
    """获取或刷新token，避免重复登录"""
    global token_manager
    
    try:
        # 如果还没有初始化，进行首次登录
        if not token_manager['is_initialized']:
            logger.info("🔄 首次登录，获取初始token...")
            
            # 创建一个只负责登录的函数，不调用持仓接口
            user_info = perform_login_only()
            
            if user_info:
                token_manager['user_info'] = user_info
                token_manager['last_login_time'] = datetime.now()
                token_manager['is_initialized'] = True
                logger.info("✅ 首次登录成功，token已缓存")
                return token_manager['user_info']
            else:
                logger.error("❌ 首次登录失败")
                return None
        
        # 如果已经初始化，检查是否需要刷新token
        user_info = token_manager['user_info']
        if not user_info:
            logger.error("❌ 用户信息为空，重新初始化")
            token_manager['is_initialized'] = False
            return get_or_refresh_token()
        
        # 检查token是否即将过期
        exp_time = user_info.get('exp', 0)
        current_time = int(datetime.now().timestamp())
        
        # 如果token还有超过5分钟的有效期，直接返回
        if exp_time > current_time + 300:  # 5分钟 = 300秒
            logger.info("✅ Token仍然有效，使用缓存token")
            return user_info
        
        # Token即将过期，尝试刷新
        logger.info("🔄 Token即将过期，尝试刷新...")
        auth_token = user_info.get('authorization', '')
        refresh_token_value = user_info.get('refresh_token', '')
        
        if not auth_token or not refresh_token_value:
            logger.error("❌ 缺少必要的token信息，重新登录")
            token_manager['is_initialized'] = False
            return get_or_refresh_token()
        
        # 调用刷新token函数
        result = refresh_token(auth_token, refresh_token_value, user_info)
        
        if result['success']:
            logger.info("✅ Token刷新成功，更新缓存")
            # 更新全局token管理器
            token_manager['user_info'] = result['updated_user_info']
            token_manager['last_login_time'] = datetime.now()
            return token_manager['user_info']
        else:
            logger.error(f"❌ Token刷新失败: {result['error']}")
            # 刷新失败，重新登录
            logger.info("🔄 Token刷新失败，重新登录...")
            token_manager['is_initialized'] = False
            return get_or_refresh_token()
            
    except Exception as error:
        logger.error(f"❌ 获取或刷新token失败: {error}")
        # 发生异常，重新初始化
        token_manager['is_initialized'] = False
        return None

def perform_login_only():
    """只执行登录，不调用其他接口"""
    try:
        # 数据库配置
        from Login_Token import DatabaseConnection, update_user_passport_status, generate_numeric_string
        import uuid
        
        db = DatabaseConnection(
            host="192.168.110.81",
            port=13306,
            database="wallet_depot",
            user="root",
            password="biya1234"
        )

        try:
            # 连接数据库
            db.connect()
            logger.info("✅ 数据库连接成功")
            
            # 用户信息
            email = "future086@teml.net"
            password = "by123456"
            
            # 生成设备信息
            device_id = generate_numeric_string(9)
            device_uuid = uuid.uuid4().hex
            logger.info(f"📱 设备ID: {device_id}")
            logger.info(f"📱 设备UUID: {device_uuid}")
            
            # 更新用户护照状态为未通过
            update_user_passport_status(db, email, False)
            
            # 创建登录用户实例
            from LoginUtil import LoginUser
            token = LoginUser(
                base_url='http://192.168.110.81:9080',
                headers={
                    'User-Agent': 'android(14)',
                    'Content-Type': 'application/json',
                    'Accept': '*/*',
                    'device-uuid': device_uuid,
                    'Connection': 'keep-alive',
                    'Accept-Language': 'zh-Hans;q=1',
                    'byplatform': 'android',
                    'device-id': device_id,
                    'AppVersionName': '2.8.600',
                    'Machine': 'samsung-SM-S9010,14,o',
                    'Host': 'dev.gapi-user.biya.in',
                    'Authorization': ''
                }
            )
            
            # 获取用户token
            logger.info(f"🔐 正在登录用户: {email}")
            user_info = token.get_token(email, password)
            
            # 更新用户护照状态为通过
            update_user_passport_status(db, email, True)
            
            # 只返回登录信息，不调用持仓接口
            return {
                "device_id": user_info['device_id'],
                "device_uuid": user_info['device_uuid'],
                "authorization": user_info['Authorization'],
                "refresh_token": user_info['refresh-token']
            }
            
        finally:
            # 关闭数据库连接
            db.close()
            logger.info("🔌 数据库连接已关闭")
        
    except Exception as e:
        logger.error(f"❌ 登录失败: {e}")
        return None

def refresh_token(auth_token, refresh_token_value, user_info):
    """刷新token接口"""
    try:
        url = "http://192.168.110.81:9080/api/nt/v1/refresh/token"
        
        headers = {
            'Content-Length': '0',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': auth_token,
            'byplatform': 'android',
            'device-id': user_info.get('device_id', ''),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': 'dev.gapi-user.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': refresh_token_value,
            'sign': user_info.get('sign', ''),
            'timestamp': str(int(datetime.now().timestamp() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        response = requests.post(f"{url}?lang=zh-cn&language=zh-cn", 
                               headers=headers, 
                               timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('code') == 200:
                refresh_data = result.get('data', {})
                
                # 更新用户信息中的token相关字段，只在数据有效时才更新
                updated_user_info = user_info.copy()
                
                # 只有当access_token不为空时才更新Authorization
                new_access_token = refresh_data.get('access_token', '')
                if new_access_token and new_access_token.strip():
                    updated_user_info['authorization'] = f"Bearer {new_access_token}"
                    logger.info(f"✅ 更新access_token: {new_access_token[:50]}...")
                else:
                    logger.warning("⚠️ access_token为空，保持原有token")
                
                # 只有当refresh_token不为空时才更新
                new_refresh_token = refresh_data.get('refresh_token', '')
                if new_refresh_token and new_refresh_token.strip():
                    updated_user_info['refresh_token'] = new_refresh_token
                    logger.info(f"✅ 更新refresh_token: {new_refresh_token[:50]}...")
                else:
                    logger.warning("⚠️ refresh_token为空，保持原有refresh_token")
                
                # 只有当device_id不为0且不为空时才更新
                new_device_id = refresh_data.get('device_id', 0)
                if new_device_id and new_device_id != 0:
                    updated_user_info['device_id'] = str(new_device_id)
                    logger.info(f"✅ 更新device_id: {new_device_id}")
                else:
                    logger.warning("⚠️ device_id为0或空，保持原有device_id")
                
                # 更新其他字段（这些字段通常不会为空）
                updated_user_info.update({
                    'id': str(refresh_data.get('id', user_info.get('id', ''))),
                    'at_exp': refresh_data.get('at_exp', user_info.get('at_exp', 0)),
                    'rt_exp': refresh_data.get('rt_exp', user_info.get('rt_exp', 0)),
                    'exp': refresh_data.get('exp', user_info.get('exp', 0))
                })
                
                logger.info("✅ Token刷新成功")
                logger.info(f"📊 新token信息:")
                logger.info(f"   - access_token: {'已更新' if new_access_token else '保持原有'}")
                logger.info(f"   - refresh_token: {'已更新' if new_refresh_token else '保持原有'}")
                logger.info(f"   - device_id: {'已更新' if new_device_id and new_device_id != 0 else '保持原有'}")
                logger.info(f"   - 过期时间: {refresh_data.get('exp', 0)}秒")
                
                return {
                    'success': True,
                    'data': refresh_data,
                    'updated_user_info': updated_user_info
                }
            else:
                logger.warning(f"⚠️ Token刷新失败: {result}")
                return {
                    'success': False,
                    'error': result.get('msg', 'Token刷新失败')
                }
        else:
            logger.error(f"❌ Token刷新接口调用失败: {response.status_code}")
            return {
                'success': False,
                'error': f'HTTP {response.status_code}'
            }
            
    except Exception as error:
        logger.error(f"❌ Token刷新失败: {error}")
        return {
            'success': False,
            'error': str(error)
        }

def auto_refresh_token_if_needed(user_info):
    """自动刷新token（如果需要）"""
    try:
        # 检查token是否即将过期（比如还有5分钟过期）
        exp_time = user_info.get('exp', 0)
        current_time = int(datetime.now().timestamp())
        
        # 如果token还有超过5分钟的有效期，不需要刷新
        if exp_time > current_time + 300:  # 5分钟 = 300秒
            logger.info("✅ Token仍然有效，无需刷新")
            return user_info
        
        logger.info("🔄 Token即将过期，开始自动刷新...")
        
        # 获取当前token信息
        auth_token = user_info.get('authorization', '')
        refresh_token_value = user_info.get('refresh_token', '')
        
        if not auth_token or not refresh_token_value:
            logger.error("❌ 缺少必要的token信息，无法刷新")
            return user_info
        
        # 调用刷新token函数
        result = refresh_token(auth_token, refresh_token_value, user_info)
        
        if result['success']:
            logger.info("✅ Token自动刷新成功")
            # 返回更新后的用户信息（可能部分字段保持原有值）
            return result['updated_user_info']
        else:
            logger.error(f"❌ Token自动刷新失败: {result['error']}")
            # 刷新失败时返回原有用户信息
            return user_info
            
    except Exception as error:
        logger.error(f"❌ 自动刷新token失败: {error}")
        return user_info

def convert_timezone_to_beijing_time(time_str, timezone_code="EDT", date_str="2025-07-17"):
    """将指定时区时间转换为北京时间"""
    try:
        # 解析时间
        local_time = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
        
        # 扩展的时区代码映射表
        timezone_mapping = {
            # 美国时区
            "EDT": "America/New_York",      # 东部夏令时间 (UTC-4)
            "EST": "America/New_York",      # 东部标准时间 (UTC-5)
            "CDT": "America/Chicago",       # 中部夏令时间 (UTC-5)
            "CST": "America/Chicago",       # 中部标准时间 (UTC-6)
            "MDT": "America/Denver",        # 山地夏令时间 (UTC-6)
            "MST": "America/Denver",        # 山地标准时间 (UTC-7)
            "PDT": "America/Los_Angeles",   # 太平洋夏令时间 (UTC-7)
            "PST": "America/Los_Angeles",   # 太平洋标准时间 (UTC-8)
            
            # 国际时区
            "UTC": "UTC",                   # 协调世界时
            "GMT": "GMT",                   # 格林威治时间
            "CET": "Europe/Paris",          # 中欧时间 (UTC+1)
            "JST": "Asia/Tokyo",            # 日本标准时间 (UTC+9)
            "HKT": "Asia/Hong_Kong",        # 香港时间 (UTC+8)
            "SGT": "Asia/Singapore",        # 新加坡时间 (UTC+8)
            
            # 添加更多常用时区代码
            "AEST": "Australia/Sydney",     # 澳洲东部标准时间
            "IST": "Asia/Kolkata",          # 印度标准时间
            "BST": "Europe/London",         # 英国夏令时间
        }
        
        # 根据时区代码选择正确的时区
        if timezone_code in timezone_mapping:
            timezone_name = timezone_mapping[timezone_code]
            try:
                source_tz = pytz.timezone(timezone_name)
                logger.info(f"✅ 时区映射成功: {timezone_code} -> {timezone_name}")
            except pytz.UnknownTimeZoneError:
                logger.warning(f"⚠️ 时区名称无效: {timezone_name}，使用EDT默认值")
                source_tz = pytz.timezone('America/New_York')
        else:
            # 尝试直接使用时区代码作为时区名称（如果是标准pytz时区名）
            try:
                source_tz = pytz.timezone(timezone_code)
                logger.info(f"✅ 直接时区匹配成功: {timezone_code}")
            except pytz.UnknownTimeZoneError:
                logger.warning(f"⚠️ 未知时区代码: {timezone_code}，使用EDT默认值")
                source_tz = pytz.timezone('America/New_York')
        
        # 设置时区
        source_time = source_tz.localize(local_time)
        
        # 转换为北京时间 (UTC+8)
        beijing_tz = pytz.timezone('Asia/Shanghai')
        beijing_time = source_time.astimezone(beijing_tz)
        
        return beijing_time.strftime("%H:%M:%S")
    except Exception as e:
        logger.error(f"❌ 时区转换失败: {e}")
        return time_str

def is_in_discount_period(discount_start, discount_end, timezone_code="EDT"):
    """判断当前时间是否在优惠时段内"""
    try:
        # 获取当前北京时间
        beijing_tz = pytz.timezone('Asia/Shanghai')
        now_beijing = datetime.now(beijing_tz)
        
        # 转换优惠时段为北京时间
        today = now_beijing.strftime("%Y-%m-%d")
        beijing_start = convert_timezone_to_beijing_time(discount_start, timezone_code, today)
        beijing_end = convert_timezone_to_beijing_time(discount_end, timezone_code, today)
        
        # 解析时间
        start_time = datetime.strptime(beijing_start, "%H:%M:%S").time()
        end_time = datetime.strptime(beijing_end, "%H:%M:%S").time()
        current_time = now_beijing.time()
        
        # 判断是否在优惠时段内
        if start_time <= end_time:
            # 同一天内的时间段
            return start_time <= current_time <= end_time
        else:
            # 跨天的时间段 (如 17:15:00 到 15:00:00)
            return current_time >= start_time or current_time <= end_time
            
    except Exception as e:
        logger.error(f"优惠时段判断失败: {e}")
        return False

def get_contract_info(symbol, auth_token, user_info=None):
    """获取合约信息"""
    try:
        url = "http://152.32.171.210:9000/spot-client/futureContract/instrument/summary"
        
        # 使用从登录获取的认证信息
        if user_info:
            device_id = user_info.get('device_id', '')
            device_uuid = user_info.get('device_uuid', '')
            refresh_token = user_info.get('refresh_token', '')
            
            # 确保所有必要字段都存在
            if not device_id or not device_uuid or not refresh_token:
                logger.error("❌ user_info中缺少必要的认证信息")
                logger.error(f"device_id: {device_id}")
                logger.error(f"device_uuid: {device_uuid}")
                logger.error(f"refresh_token: {refresh_token[:50] if refresh_token else 'None'}")
                return None
        else:
            logger.error("❌ 未提供user_info，无法获取合约信息")
            return None
        
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': auth_token,  # 直接使用完整的Authorization头
            'byplatform': 'android',
            'device-id': device_id,
            'device-uuid': device_uuid,
            'host': 'dev.gapi-futures-order.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': refresh_token,
            'sign': '77C67B554E0408800C38E4B433F0B18E',
            'timestamp': str(int(datetime.now().timestamp() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        data = {"symbols": symbol}
        
        logger.info(f"🔄 调用合约信息API，标的: {symbol}, token: {auth_token[:50]}...")
        logger.info(f"📱 Device-ID: {device_id}")
        logger.info(f"📱 Device-UUID: {device_uuid}")
        
        response = requests.post(url, headers=headers, json=data, timeout=10)
        response.raise_for_status()
        
        result = response.json()
        logger.info(f"合约信息获取成功: {symbol}")
        return result
        
    except Exception as e:
        logger.error(f"获取合约信息失败: {e}")
        return None

def get_orders_data(auth_token, user_info=None):
    """获取挂单数据"""
    try:
        url = "http://192.168.110.81:9080/api/v1/order/list?lang=zh-cn&language=zh-cn"
        
        # 使用从登录获取的认证信息
        if user_info:
            device_id = user_info.get('device_id', '')
            device_uuid = user_info.get('device_uuid', '')
            refresh_token = user_info.get('refresh_token', '')
            
            # 确保所有必要字段都存在
            if not device_id or not device_uuid or not refresh_token:
                logger.error("❌ user_info中缺少必要的认证信息")
                logger.error(f"device_id: {device_id}")
                logger.error(f"device_uuid: {device_uuid}")
                logger.error(f"refresh_token: {refresh_token[:50] if refresh_token else 'None'}")
                return None
        else:
            logger.error("❌ 未提供user_info，无法获取挂单数据")
            return None
        
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': auth_token,  # 直接使用完整的Authorization头
            'byplatform': 'android',
            'device-id': device_id,
            'device-uuid': device_uuid,
            'host': 'dev.gapi-futures-order.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': refresh_token,
            'sign': 'B260411EC2FF1C7294C297F0142CA319',
            'timestamp': str(int(datetime.now().timestamp() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        data = {
            "page": 1,
            "page_size": 500,
            "status": 0  # 只获取未成交的挂单
        }
        
        logger.info(f"🔄 调用挂单API，使用token: {auth_token[:50]}...")
        logger.info(f"📱 Device-ID: {device_id}")
        logger.info(f"📱 Device-UUID: {device_uuid}")
        logger.info(f"🔄 Refresh-Token: {refresh_token[:50] if refresh_token else 'None'}...")
        logger.info(f"📋 请求数据: {data}")
        
        response = requests.post(url, headers=headers, json=data, timeout=10)
        response.raise_for_status()
        
        result = response.json()
        logger.info(f"挂单数据获取成功，响应码: {result.get('code')}")
        logger.info(f"📋 挂单API完整响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
        
        # 详细分析返回数据
        if result.get('code') == 200:
            orders_data = result.get('data', {}).get('list') or []  # 修复：当list为null时返回空数组
            logger.info(f"📊 挂单数量: {len(orders_data)}")
            
            if orders_data:
                logger.info("📋 挂单详情:")
                for i, order_item in enumerate(orders_data):
                    order = order_item.get('order', {})
                    symbol = order.get('symbol', 'N/A')
                    qty = order.get('quantity', 'N/A')
                    trade_type = order.get('trade_type', 'N/A')
                    status = order.get('status', 'N/A')
                    logger.info(f"  订单{i+1}: 标的={symbol}, 类型={trade_type}, 数量={qty}, 状态={status}")
            else:
                logger.info("📊 没有找到任何挂单")
        else:
            logger.warning(f"⚠️ 挂单API返回异常: {result}")
        
        return result
        
    except Exception as e:
        logger.error(f"获取挂单数据失败: {e}")
        return None

def get_margin_data_with_discount(contract_data, position_direction):
    """根据优惠时段和持仓方向获取保证金数据"""
    try:
        if not contract_data or 'data' not in contract_data or not contract_data['data']:
            return None
            
        contract = contract_data['data'][0]
        
        # 获取基础时区信息（新增，不影响现有逻辑）
        base_zone_id = contract.get('zoneId', '')
        
        # 获取优惠时段信息（保持原有逻辑）
        discount_start = contract.get('discountedStartAt', '17:15:00')
        discount_end = contract.get('discountedEndAt', '15:00:00')
        timezone_code = contract.get('discountedTimeZoneCode', 'CDT')
        
        # 记录时区信息用于调试和未来扩展
        logger.info(f"📍 时区信息 - 基础时区: {base_zone_id}, 优惠时段时区: {timezone_code}")
        
        # 判断是否在优惠时段内（保持原有逻辑）
        is_discount = is_in_discount_period(discount_start, discount_end, timezone_code)
        
        # 根据持仓方向获取非优惠时段的保证金
        if position_direction == 'long':
            normal_initial_margin = contract.get('longInitialMargin', 0)
            normal_maintenance_margin = contract.get('longMaintenanceMargin', 0)
        else:  # short
            normal_initial_margin = contract.get('shortInitialMargin', 0)
            normal_maintenance_margin = contract.get('shortMaintenanceMargin', 0)
        
        # 获取优惠时段的保证金（不分多空）
        discount_initial_margin = contract.get('discountedDayInitialMargin', 0)
        discount_maintenance_margin = contract.get('discountedDayMaintenanceMargin', 0)
        
        return {
            # 非优惠时段的保证金（根据持仓方向）
            'initial_margin': normal_initial_margin,
            'maintenance_margin': normal_maintenance_margin,
            # 优惠时段的保证金（不分多空）
            'discount_initial_margin': discount_initial_margin,
            'discount_maintenance_margin': discount_maintenance_margin,
            # 当前是否使用优惠保证金
            'use_discount': is_discount,
            'is_discount_period': is_discount,
            'discount_start': discount_start,
            'discount_end': discount_end,
            'timezone_code': timezone_code,
            # 新增：基础时区信息（不影响现有功能）
            'base_zone_id': base_zone_id
        }
        
    except Exception as e:
        logger.error(f"保证金数据计算失败: {e}")
def extract_currency_from_contract_data(contract_data):
    """从合约数据中提取币种信息"""
    try:
        if not contract_data or 'data' not in contract_data or not contract_data['data']:
            return None
            
        contract = contract_data['data'][0]
        
        # 尝试从多个可能的字段获取币种信息
        currency_fields = [
            'currency',           # 最直接的字段
            'quoteCurrency',      # 报价币种  
            'baseCurrency',       # 基础币种
            'settlementCurrency', # 结算币种
            'marginalCurrency',   # 保证金币种
            'tradeCurrency',      # 交易币种
            'unitCurrency',       # 单位币种
        ]
        
        for field in currency_fields:
            currency = contract.get(field, '').strip().upper()
            if currency and currency != '':
                logger.info(f"✅ 从合约数据字段 '{field}' 提取到币种: {currency}")
                return currency
        
        # 如果没有直接的币种字段，尝试从其他字段推断
        symbol = contract.get('symbol', '')
        if symbol:
            if symbol.startswith('HSI'):
                logger.info(f"✅ 从Symbol前缀推断币种: {symbol} → HKD")
                return 'HKD'
            elif symbol.startswith('FVS'):
                logger.info(f"✅ 从Symbol前缀推断币种: {symbol} → EUR") 
                return 'EUR'
        
        logger.warning("⚠️ 合约数据中未找到币种信息，所有字段都为空")
        return None
        
    except Exception as e:
        logger.error(f"❌ 提取币种失败: {str(e)}")
        return None

def update_positions_with_contract_currency(positions_data, get_contract_info_func, auth_token, user_info):
    """更新持仓数据中的币种信息（使用合约API的正确数据）"""
    try:
        logger.info("🔄 开始从合约API更新持仓币种信息...")
        updated_count = 0
        
        for position in positions_data:
            symbol = position.get('symbol')
            original_currency = position.get('currency', '')
            
            if not symbol:
                continue
                
            logger.info(f"🔍 正在为 {symbol} 获取正确币种信息...")
            
            # 获取合约信息
            contract_data = get_contract_info_func(symbol, auth_token, user_info)
            if contract_data and contract_data.get('code') == 200:
                # 提取正确的币种信息
                correct_currency = extract_currency_from_contract_data(contract_data)
                
                if correct_currency and correct_currency != original_currency:
                    # 更新币种信息
                    position['currency'] = correct_currency
                    logger.info(f"✅ 币种更新: {symbol} {original_currency} → {correct_currency}")
                    updated_count += 1
                elif correct_currency and correct_currency == original_currency:
                    logger.info(f"ℹ️ 币种正确: {symbol} = {correct_currency}")
                else:
                    logger.warning(f"⚠️ {symbol} 无法获取正确币种，保持原值: {original_currency}")
            else:
                logger.warning(f"⚠️ {symbol} 合约信息获取失败，保持原币种: {original_currency}")
        
        logger.info(f"🎉 币种信息更新完成！共更新 {updated_count} 个持仓")
        return positions_data
        
    except Exception as e:
        logger.error(f"❌ 更新持仓币种信息失败: {str(e)}")
        return positions_data  # 出错时返回原数据
@app.route('/api/positions', methods=['GET'])
def get_positions():
    """获取持仓数据接口"""
    try:
        logger.info("🔄 收到持仓数据请求")
        
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({
                "success": False,
                "message": "获取token失败",
                "data": [],
                "user_info": {}
            }), 500
        
        auth_token = user_info.get('authorization', '')
        if not auth_token:
            return jsonify({
                "success": False,
                "message": "未获取到有效的token",
                "data": [],
                "user_info": {}
            }), 500
        
        logger.info(f"✅ 使用token管理器获取认证信息: {auth_token[:50]}...")
        
        # 调用持仓接口获取数据
        try:
            from Login_Token import call_futures_position_api_for_data
            
            # 转换user_info格式以匹配call_futures_position_api_for_data的期望
            formatted_user_info = {
                'Authorization': user_info.get('authorization', ''),  # 转换为大写
                'device_id': user_info.get('device_id', ''),
                'device_uuid': user_info.get('device_uuid', ''),
                'refresh-token': user_info.get('refresh_token', '')  # 转换为连字符格式
            }
            
            logger.info(f"🔧 格式转换:")
            logger.info(f"   原始authorization: {user_info.get('authorization', '')[:50]}...")
            logger.info(f"   转换后Authorization: {formatted_user_info['Authorization'][:50]}...")
            logger.info(f"   原始refresh_token: {user_info.get('refresh_token', '')[:50]}...")
            logger.info(f"   转换后refresh-token: {formatted_user_info['refresh-token'][:50]}...")
            
            positions_data = call_futures_position_api_for_data(formatted_user_info)
            
            if positions_data is not None:  # 修复：允许空数组正常处理，只有None才报错
                # 获取挂单数据，用于添加在途数量字段
                logger.info("🔄 获取挂单数据，用于添加在途数量字段...")
                orders_data = get_orders_data(auth_token, user_info)
                orders_by_symbol = {}
                
                if orders_data and orders_data.get('code') == 200:
                    # 按标的分组挂单数据
                    orders_list = orders_data.get('data', {}).get('list') or []  # 修复：防止list为null
                    for order_item in orders_list:
                        order = order_item.get('order', {})
                        symbol = order.get('symbol', '')
                        qty = float(order.get('quantity', 0))
                        trade_type = order.get('trade_type', 'OS')
                        is_short = order.get('is_short', 0)
                        status = order.get('status', 0)
                        
                        # 只处理未成交的挂单
                        if symbol and qty > 0 and status == 0:
                            if symbol not in orders_by_symbol:
                                orders_by_symbol[symbol] = {'long': 0, 'short': 0}
                            
                            # 判断多空方向
                            if trade_type == 'OS':  # 空头开仓
                                orders_by_symbol[symbol]['short'] += qty
                                logger.info(f"📊 {symbol}: 空头开仓挂单，数量={qty}")
                            elif trade_type == 'OL':  # 多头开仓
                                orders_by_symbol[symbol]['long'] += qty
                                logger.info(f"📊 {symbol}: 多头开仓挂单，数量={qty}")
                            # 其他类型不计入在途数量
                    
                    logger.info(f"📊 获取到挂单数据: {orders_by_symbol}")
                else:
                    logger.warning("⚠️ 挂单数据获取失败，在途数量将设为0")
                
                # 为每个持仓获取合约信息和挂单数据
                for position in positions_data:
                    symbol = position.get('symbol')
                    direction = position.get('p_side', 'LONG').lower()
                    
                    # 添加在途数量字段
                    if symbol in orders_by_symbol:
                        symbol_orders = orders_by_symbol[symbol]
                        position['long_pending'] = symbol_orders.get('long', 0)
                        position['short_pending'] = symbol_orders.get('short', 0)
                        logger.info(f"📊 {symbol}: 多头在途={position['long_pending']}, 空头在途={position['short_pending']}")
                    else:
                        position['long_pending'] = 0
                        position['short_pending'] = 0
                        logger.info(f"📊 {symbol}: 无挂单数据，在途数量设为0")
                    
                    # 获取合约信息并计算保证金
                    logger.info(f"🔄 调用合约信息API，标的: {symbol}, token: {auth_token[:50]}...")
                    logger.info(f"📱 Device-ID: {user_info.get('device_id', '')}")
                    logger.info(f"📱 Device-UUID: {user_info.get('device_uuid', '')}")
                    
                    contract_data = get_contract_info(symbol, auth_token, user_info)
                    logger.info(f"🔄 合约信息: {contract_data}")
                    if contract_data and contract_data.get('code') == 200:
                        logger.info(f"✅ 合约信息获取成功: {symbol}")
                        
                        # 计算保证金数据
                        margin_data = get_margin_data_with_discount(contract_data, direction)
                        if margin_data:
                            position['margin_data'] = margin_data
                            logger.info(f"✅ 持仓 {symbol} 保证金数据更新完成")
                        else:
                            logger.warning(f"⚠️ 持仓 {symbol} 保证金数据计算失败")
                    else:
                        logger.warning(f"⚠️ 持仓 {symbol} 合约信息获取失败")
                
                # 🆕 从合约API更新正确的币种信息
                logger.info("🔄 开始更新持仓币种信息...")
                positions_data = update_positions_with_contract_currency(
                    positions_data, 
                    get_contract_info, 
                    auth_token, 
                    user_info
                )
                
                return jsonify({
                    "success": True,
                    "message": "持仓数据获取成功",
                    "data": positions_data,  # 现在包含正确的币种信息
                    "orders_by_symbol": orders_by_symbol,  # 添加完整的在途数据
                    "user_info": user_info
                })
            else:
                return jsonify({
                    "success": False,
                    "message": "持仓数据获取失败",
                    "data": [],
                    "orders_by_symbol": {},  # 添加空的在途数据
                    "user_info": user_info
                }), 500
                
        except Exception as e:
            logger.error(f"❌ 获取持仓数据失败: {str(e)}")
            return jsonify({
                "success": False,
                "message": f"获取持仓数据失败: {str(e)}",
                "data": [],
                "orders_by_symbol": {},  # 添加空的在途数据
                "user_info": user_info
            }), 500
            
    except Exception as e:
        logger.error(f"❌ 获取持仓数据失败: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"获取持仓数据失败: {str(e)}",
            "data": [],
            "orders_by_symbol": {},  # 添加空的在途数据
            "user_info": {}
        }), 500

@app.route('/api/orders', methods=['GET'])
def get_orders():
    """获取挂单数据接口"""
    try:
        logger.info("🔄 收到挂单数据请求")
        
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({
                "success": False,
                "message": "获取token失败",
                "data": {}
            }), 500
        
        auth_token = user_info.get('authorization', '')
        if not auth_token:
            return jsonify({
                "success": False,
                "message": "未获取到有效的token",
                "data": {}
            }), 500
                
        logger.info(f"✅ 使用token管理器获取认证信息: {auth_token[:50]}...")
        
        orders_result = get_orders_data(auth_token, user_info)
        if orders_result and orders_result.get('code') == 200:
            return jsonify({
                "success": True,
                "message": "挂单数据获取成功",
                "data": orders_result.get('data', {})
            })
        else:
            return jsonify({
                "success": False,
                "message": f"挂单数据获取失败: {orders_result}",
                "data": {},
                "orders_by_symbol": {} # 添加空的在途数据
            }), 500
            
    except Exception as e:
        logger.error(f"❌ 获取挂单数据失败: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"获取挂单数据失败: {str(e)}",
            "data": {},
            "orders_by_symbol": {} # 添加空的在途数据
        }), 500

@app.route('/api/contract/<symbol>', methods=['GET'])
def get_contract_info_api(symbol):
    """获取合约信息接口"""
    try:
        logger.info(f"🔄 收到合约信息请求: {symbol}")
        
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({
                "success": False,
                "message": "获取token失败",
                "data": None
            }), 500
        
        auth_token = user_info.get('authorization', '')
        if not auth_token:
            return jsonify({
                "success": False,
                "message": "未获取到有效的token",
                "data": None
            }), 500
                
        logger.info(f"✅ 使用token管理器获取认证信息: {auth_token[:50]}...")
        
        contract_data = get_contract_info(symbol, auth_token, user_info)
        if contract_data:
            return jsonify({
                "success": True,
                "message": "合约信息获取成功",
                "data": contract_data
            })
        else:
            return jsonify({
                "success": False,
                "message": "合约信息获取失败",
                "data": None
            }), 500
            
    except Exception as e:
        logger.error(f"❌ 获取合约信息失败: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"获取合约信息失败: {str(e)}",
            "data": None
        }), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查接口"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "message": "服务器运行正常"
    })

# 新增：获取合约保证金信息API - 专门用于纯在途单计算
@app.route('/api/contract-margin/<symbol>', methods=['GET'])
def get_contract_margin_info(symbol):
    """获取合约保证金信息（包含优惠时段判断）- 专门用于纯在途单计算"""
    try:
        logger.info(f"🔄 收到合约保证金信息请求: {symbol}")
        
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({
                "success": False,
                "message": "获取token失败",
                "data": None
            }), 500
        
        auth_token = user_info.get('authorization', '')
        if not auth_token:
            return jsonify({
                "success": False,
                "message": "未获取到有效的token",
                "data": None
            }), 500
                
        logger.info(f"✅ 使用token管理器获取认证信息: {auth_token[:50]}...")
        
        # 获取合约信息
        contract_data = get_contract_info(symbol, auth_token, user_info)
        if contract_data and contract_data.get('code') == 200:
            # 默认按多头方向计算保证金数据（纯在途单场景）
            margin_data = get_margin_data_with_discount(contract_data, 'long')
            
            # 🔄 新增：提取币种信息
            currency = extract_currency_from_contract_data(contract_data)
            logger.info(f"💱 提取到币种信息: {symbol} → {currency}")
            
            if margin_data:
                # 获取时区转换后的北京时间信息
                beijing_tz = pytz.timezone('Asia/Shanghai')
                now_beijing = datetime.now(beijing_tz)
                today = now_beijing.strftime("%Y-%m-%d")
                
                # 转换优惠时段为北京时间
                timezone_code = margin_data.get('timezone_code', 'EDT')
                beijing_start = convert_timezone_to_beijing_time(margin_data.get('discount_start', '17:15:00'), timezone_code, today)
                beijing_end = convert_timezone_to_beijing_time(margin_data.get('discount_end', '15:00:00'), timezone_code, today)
                
                # 构建详细的返回数据
                detailed_data = {
                    **margin_data,  # 包含原有的所有字段
                    # 新增：详细展示信息
                    'symbol': symbol,
                    'currency': currency,  # 🔄 新增currency字段
                    'beijing_current_time': now_beijing.strftime("%Y-%m-%d %H:%M:%S"),
                    'beijing_discount_start': beijing_start,
                    'beijing_discount_end': beijing_end,
                    'discount_period_cdt': f"{margin_data.get('discount_start', '17:15:00')} - {margin_data.get('discount_end', '15:00:00')} ({margin_data.get('timezone_code', 'EDT')})",
                    'discount_period_beijing': f"{beijing_start} - {beijing_end} (北京时间)",
                    'effective_initial_margin': margin_data.get('discount_initial_margin') if margin_data.get('use_discount') else margin_data.get('initial_margin'),
                    'effective_maintenance_margin': margin_data.get('discount_maintenance_margin') if margin_data.get('use_discount') else margin_data.get('maintenance_margin')
                }
                
                logger.info(f"✅ 合约保证金信息获取成功: {symbol}")
                logger.info(f"📊 保证金数据: 使用优惠={margin_data.get('use_discount')}, 初始保证金={margin_data.get('initial_margin')}, 优惠初始保证金={margin_data.get('discount_initial_margin')}")
                logger.info(f"🕐 北京时间: {detailed_data['beijing_current_time']}")
                logger.info(f"⏰ 优惠时段(北京时间): {detailed_data['discount_period_beijing']}")
                
                return jsonify({
                    "success": True,
                    "message": "合约保证金信息获取成功",
                    "data": detailed_data
                })
            else:
                return jsonify({
                    "success": False,
                    "message": "保证金数据计算失败",
                    "data": None
                }), 500
        else:
            return jsonify({
                "success": False,
                "message": "合约信息获取失败",
                "data": None
            }), 500
            
    except Exception as e:
        logger.error(f"❌ 获取合约保证金信息失败: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"获取合约保证金信息失败: {str(e)}",
            "data": None
        }), 500

# 新增：已实现盈亏计算接口
@app.route('/api/calculate-realized-profit-loss', methods=['GET'])
def calculate_realized_profit_loss():
    """计算已实现盈亏"""
    try:
        logger.info("🔄 收到已实现盈亏计算请求")
        
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({
                'success': False,
                'message': '获取token失败'
            }), 500
        
        # 获取所有标的的已实现盈亏
        total_realized_profit_loss = 0
        symbols_processed = 0
        
        # 获取历史持仓标的列表
        history_symbols = get_history_positions_symbols()
        logger.info(f"📊 历史持仓标的: {history_symbols}")
        
        # 获取当前持仓标的列表
        current_symbols = get_current_positions_symbols()
        logger.info(f"📊 当前持仓标的: {current_symbols}")
        
        # 合并去重
        all_symbols = list(set(history_symbols + current_symbols))
        logger.info(f"📊 去重后标的总数: {len(all_symbols)}")
        
        for symbol in all_symbols:
            try:
                # 获取该标的的盈亏明细
                symbol_realized = get_symbol_profit_loss_detail(symbol)
                if symbol_realized is not None:
                    total_realized_profit_loss += symbol_realized
                    symbols_processed += 1
                    logger.info(f"💰 {symbol}: {symbol_realized}")
                else:
                    logger.warning(f"⚠️ {symbol}: 获取失败")
            except Exception as e:
                logger.error(f"❌ {symbol} 处理失败: {e}")
        
        logger.info(f"🎯 计算完成 - 处理标的: {symbols_processed}, 总已实现盈亏: {total_realized_profit_loss}")
        
        return jsonify({
            'success': True,
            'data': {
                'total_realized_profit_loss': total_realized_profit_loss,
                'symbols_processed': symbols_processed,
                'total_symbols': len(all_symbols)
            }
        })
        
    except Exception as error:
        logger.error(f"❌ 计算已实现盈亏失败: {error}")
        return jsonify({
            'success': False,
            'message': str(error)
        }), 500

@app.route('/api/refresh-token', methods=['POST'])
def refresh_token_api():
    """刷新token接口"""
    try:
        logger.info("🔄 收到刷新token请求")
        
        # 获取请求数据
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '缺少请求数据'
            }), 400
        
        auth_token = data.get('auth_token')
        refresh_token_value = data.get('refresh_token')
        user_info = data.get('user_info', {})
        
        if not auth_token or not refresh_token_value:
            return jsonify({
                'success': False,
                'message': '缺少必要的token参数'
            }), 400
        
        # 调用刷新token函数
        result = refresh_token(auth_token, refresh_token_value, user_info)
        
        if result['success']:
            return jsonify({
                'success': True,
                'data': result['data'],
                'message': 'Token刷新成功',
                'updated_user_info': result['updated_user_info']
            })
        else:
            return jsonify({
                'success': False,
                'message': result['error']
            }), 500
            
    except Exception as error:
        logger.error(f"❌ 刷新token接口异常: {error}")
        return jsonify({
            'success': False,
            'message': str(error)
        }), 500

def get_unique_symbols():
    """获取去重后的标的symbol列表"""
    try:
        # 获取历史仓位接口数据
        history_symbols = get_history_positions_symbols()
        
        # 获取当前持仓接口数据
        current_symbols = get_current_positions_symbols()
        
        # 合并并去重
        all_symbols = set(history_symbols + current_symbols)
        
        return list(all_symbols)
        
    except Exception as error:
        logger.error(f"❌ 获取标的列表失败: {error}")
        return []

def get_history_positions_symbols():
    """获取历史仓位接口的标的symbol列表"""
    try:
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            logger.error("❌ 获取认证信息失败")
            return []
        
        auth_token = user_info.get('authorization', '')
        if not auth_token:
            logger.error("❌ 未获取到有效的token")
            return []
        
        url = "http://192.168.110.81:9080/api/v1/futures-contract/asset/get-position-list"
        
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': auth_token,
            'byplatform': 'android',
            'device-id': user_info.get('device_id', ''),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': 'dev.gapi-futures-contract.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh_token', ''),
            'sign': user_info.get('sign', ''),
            'timestamp': str(int(datetime.now().timestamp() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        data = {
            "st_timestamp": 0,
            "close_status": "",
            "p_side": "",
            "symbol": "",
            "page": 1,
            "category": "history",
            "et_timestamp": 0,
            "page_size": 20
        }
        
        response = requests.post(f"{url}?lang=zh-cn&language=zh-cn", 
                               headers=headers, 
                               json=data, 
                               timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('code') == 200 and result.get('data'):
                symbols = []
                for item in result['data']:
                    if item.get('symbol'):
                        symbols.append(item['symbol'])
                logger.info(f"✅ 历史仓位接口获取到 {len(symbols)} 个标的")
                return symbols
            else:
                logger.warning(f"⚠️ 历史仓位接口返回异常: {result}")
                return []
        else:
            logger.error(f"❌ 历史仓位接口调用失败: {response.status_code}")
            return []
            
    except Exception as error:
        logger.error(f"❌ 获取历史仓位标的失败: {error}")
        return []

def get_current_positions_symbols():
    """获取当前持仓接口的标的symbol列表"""
    try:
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            logger.error("❌ 获取认证信息失败")
            return []
        
        auth_token = user_info.get('authorization', '')
        if not auth_token:
            logger.error("❌ 未获取到有效的token")
            return []
        
        url = "http://192.168.110.81:9080/api/v1/futures-contract/asset/get-position-list"
        
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': auth_token,
            'byplatform': 'android',
            'device-id': user_info.get('device_id', ''),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': 'dev.gapi-futures-contract.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh_token', ''),
            'sign': user_info.get('sign', ''),
            'timestamp': str(int(datetime.now().timestamp() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        data = {
            "st_timestamp": 0,
            "close_status": "",
            "p_side": "",
            "symbol": "",
            "page": 1,
            "category": "current",
            "et_timestamp": 0,
            "page_size": 20
        }
        
        response = requests.post(f"{url}?lang=zh-cn&language=zh-cn", 
                               headers=headers, 
                               json=data, 
                               timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('code') == 200 and result.get('data'):
                symbols = []
                for item in result['data']:
                    if item.get('symbol'):
                        symbols.append(item['symbol'])
                logger.info(f"✅ 当前持仓接口获取到 {len(symbols)} 个标的")
                return symbols
            else:
                logger.warning(f"⚠️ 当前持仓接口返回异常: {result}")
                return []
        else:
            logger.error(f"❌ 当前持仓接口调用失败: {response.status_code}")
            return []
            
    except Exception as error:
        logger.error(f"❌ 获取当前持仓标的失败: {error}")
        return []

def get_symbol_profit_loss_detail(symbol):
    """获取指定标的的盈亏明细数据"""
    try:
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            logger.error("❌ 获取认证信息失败")
            return None
        
        auth_token = user_info.get('authorization', '')
        if not auth_token:
            logger.error("❌ 未获取到有效的token")
            return None
        
        url = "http://192.168.110.81:9080/api/v1/futures-contract/asset/profit-loss-detail-list"
        
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': auth_token,
            'byplatform': 'android',
            'device-id': user_info.get('device_id', ''),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': 'dev.gapi-futures-contract.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh_token', ''),
            'sign': user_info.get('sign', ''),
            'timestamp': str(int(datetime.now().timestamp() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        data = {
            "symbol": symbol
        }
        
        response = requests.post(f"{url}?lang=zh-cn&language=zh-cn", 
                               headers=headers, 
                               json=data, 
                               timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('code') == 200 and result.get('data'):
                # 累加该标的的已实现盈亏
                total_realized = 0
                for record in result['data']:
                    realized = float(record.get('realized', 0)) if record.get('realized') else 0
                    total_realized += realized
                
                logger.info(f"✅ {symbol} 盈亏明细获取成功，已实现盈亏: {total_realized}")
                return total_realized
            else:
                logger.warning(f"⚠️ {symbol} 盈亏明细接口返回异常: {result}")
                return None
        else:
            logger.error(f"❌ {symbol} 盈亏明细接口调用失败: {response.status_code}")
            return None
            
    except Exception as error:
        logger.error(f"❌ 获取 {symbol} 盈亏明细失败: {error}")
        return None

# 新增：获取在途数据API - 不修改现有代码
@app.route('/api/pending-orders', methods=['GET'])
def get_pending_orders():
    """获取在途数据API - 新增功能"""
    try:
        logger.info("🔄 收到在途数据请求")
        
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({
                "success": False,
                "message": "获取token失败",
                "data": {}
            }), 500
        
        auth_token = user_info.get('authorization', '')
        if not auth_token:
            return jsonify({
                "success": False,
                "message": "未获取到有效的token",
                "data": {}
            }), 500
                
        logger.info(f"✅ 使用token管理器获取认证信息: {auth_token[:50]}...")
        
        # 获取挂单数据
        orders_data = get_orders_data(auth_token, user_info)
        if orders_data and orders_data.get('code') == 200:
            # 按标的分组挂单数据
            orders_by_symbol = {}
            orders_list = orders_data.get('data', {}).get('list') or []  # 修复：防止list为null
            for order_item in orders_list:
                order = order_item.get('order', {})
                symbol = order.get('symbol', '')
                qty = float(order.get('quantity', 0))
                trade_type = order.get('trade_type', 'OS')
                is_short = order.get('is_short', 0)
                status = order.get('status', 0)
                
                # 只处理未成交的挂单
                if symbol and qty > 0 and status == 0:
                    if symbol not in orders_by_symbol:
                        orders_by_symbol[symbol] = {'long': 0, 'short': 0}
                    
                    # 判断多空方向
                    if trade_type == 'OS':  # 开仓
                        if is_short == 1:   # 空头开仓
                            orders_by_symbol[symbol]['short'] += qty
                        else:               # 多头开仓
                            orders_by_symbol[symbol]['long'] += qty
                    # 平仓订单不计入在途数量
            logger.info(f"📊 获取到在途数据: {orders_by_symbol}")
            
            return jsonify({
                "success": True,
                "message": "在途数据获取成功",
                "data": orders_by_symbol
            })
        else:
            return jsonify({
                "success": False,
                "message": f"在途数据获取失败: {orders_data}",
                "data": {},
                "orders_by_symbol": {} # 添加空的在途数据
            }), 500
            
    except Exception as e:
        logger.error(f"❌ 获取在途数据失败: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"获取在途数据失败: {str(e)}",
            "data": {},
            "orders_by_symbol": {} # 添加空的在途数据
        }), 500

# 新增：费用冻结计算API - 不修改现有代码
@app.route('/api/calculate-fee-freeze-by-mode', methods=['POST'])
def calculate_fee_freeze_by_mode():
    """计算四种模式的费用冻结 - 新增功能"""
    try:
        logger.info("🔄 收到费用冻结计算请求")
        
        # 获取请求数据
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '缺少请求数据'
            }), 400
        
        positions = data.get('positions', [])
        mode = data.get('mode', 'normal')
        logger.info(f"📊 计算模式: {mode}, 持仓数量: {len(positions)}")
        
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({
                'success': False,
                'message': '获取token失败'
            }), 500
        
        # 获取在途数据
        auth_token = user_info.get('authorization', '')
        orders_data = get_orders_data(auth_token, user_info)
        orders_by_symbol = {}
        
        if orders_data and orders_data.get('code') == 200:
            orders_list = orders_data.get('data', {}).get('list') or []  # 修复：防止list为null
            for order_item in orders_list:
                order = order_item.get('order', {})
                symbol = order.get('symbol', '')
                qty = float(order.get('quantity', 0))
                trade_type = order.get('trade_type', 'OS')
                is_short = order.get('is_short', 0)
                status = order.get('status', 0)
                
                # 只处理未成交的挂单
                if symbol and qty > 0 and status == 0:
                    if symbol not in orders_by_symbol:
                        orders_by_symbol[symbol] = {'long': 0, 'short': 0}
                    
                    # 判断多空方向
                    if trade_type == 'OS':  # 空头开仓
                        orders_by_symbol[symbol]['short'] += qty
                    elif trade_type == 'OL':  # 多头开仓
                        orders_by_symbol[symbol]['long'] += qty
                    # 其他类型不计入在途数量
            
            logger.info(f"📊 获取到在途数据: {orders_by_symbol}")
        
        # 新增：兼容所有委托模式
        if mode == 'all_orders':
            logger.info(" 使用新增模式：所有委托模式 - 直接计算所有委托费用")
            
            # 直接计算所有委托的费用冻结，不进行持仓过滤
            # 复用现有的费用计算函数，但传入空的持仓数组
            fee_freeze_result = calculate_fee_freeze_for_symbols([], user_info, orders_by_symbol)
            logger.info(f"📊 所有委托模式费用冻结计算结果: {fee_freeze_result}")
            
            return jsonify({
                'success': True,
                'data': {
                    'mode': mode,
                    'total_fee_freeze': fee_freeze_result['total_fee_freeze'],
                    'symbols_detail': fee_freeze_result['symbols_detail'],
                    'filtered_positions_count': len(orders_by_symbol),  # 所有委托数量
                    'orders_by_symbol': orders_by_symbol,
                    'note': '新增模式：忽略持仓，直接计算所有委托费用'
                }
            })
        
        # 原有逻辑保持不变
        logger.info(f" 使用原有模式: {mode} - 按持仓过滤计算")
        
        # 按模式过滤持仓
        filtered_positions = filter_positions_by_mode(positions, mode)
        logger.info(f"📊 过滤后持仓数量: {len(filtered_positions)}")
        
        # 计算费用冻结 - 基于在途数据计算，而不是基于持仓数据
        fee_freeze_result = calculate_fee_freeze_for_symbols(filtered_positions, user_info, orders_by_symbol)
        logger.info(f"📊 费用冻结计算结果: {fee_freeze_result}")
        
        return jsonify({
            'success': True,
            'data': {
                'mode': mode,
                'total_fee_freeze': fee_freeze_result['total_fee_freeze'],
                'symbols_detail': fee_freeze_result['symbols_detail'],
                'filtered_positions_count': len(filtered_positions),
                'orders_by_symbol': orders_by_symbol
            }
        })
        
    except Exception as error:
        logger.error(f"❌ 计算费用冻结失败: {error}")
        return jsonify({
            'success': False,
            'message': str(error)
        }), 500

def filter_positions_by_mode(positions, mode):
    """按模式过滤持仓 - 新增函数"""
    try:
        if mode == 'normal':
            return filter_normal_mode(positions)
        elif mode == 'hedge':
            return filter_hedge_mode(positions)
        elif mode == 'lock':
            return filter_lock_mode(positions)
        elif mode == 'mixed':
            return filter_mixed_mode(positions)
        else:
            logger.warning(f"⚠️ 未知模式: {mode}, 使用普通模式")
            return filter_normal_mode(positions)
    except Exception as e:
        logger.error(f"❌ 过滤持仓失败: {e}")
        return positions

def filter_normal_mode(positions):
    """普通模式过滤 - 新增函数"""
    # 普通模式：直接返回所有持仓
    return positions

def filter_hedge_mode(positions):
    """对冲模式过滤 - 新增函数"""
    try:
        # 按标的分组
        symbols_data = {}
        for position in positions:
            symbol = position.get('symbol', '')
            direction = position.get('p_side', 'LONG')
            qty = float(position.get('qty', 0))
            
            if symbol not in symbols_data:
                symbols_data[symbol] = {'long': 0, 'short': 0}
            
            if direction == 'LONG':
                symbols_data[symbol]['long'] += qty
            else:
                symbols_data[symbol]['short'] += qty
        
        # 对冲模式：只保留有对冲的标的
        filtered_positions = []
        for position in positions:
            symbol = position.get('symbol', '')
            if symbol in symbols_data:
                long_qty = symbols_data[symbol]['long']
                short_qty = symbols_data[symbol]['short']
                # 只有同时有多空持仓的才保留
                if long_qty > 0 and short_qty > 0:
                    filtered_positions.append(position)
        
        logger.info(f"📊 对冲模式过滤: {len(positions)} -> {len(filtered_positions)}")
        return filtered_positions
    except Exception as e:
        logger.error(f"❌ 对冲模式过滤失败: {e}")
        return positions

def filter_lock_mode(positions):
    """锁仓模式过滤 - 新增函数"""
    try:
        # 按标的分组
        symbols_data = {}
        for position in positions:
            symbol = position.get('symbol', '')
            direction = position.get('p_side', 'LONG')
            qty = float(position.get('qty', 0))
            
            if symbol not in symbols_data:
                symbols_data[symbol] = {'long': 0, 'short': 0}
            
            if direction == 'LONG':
                symbols_data[symbol]['long'] += qty
            else:
                symbols_data[symbol]['short'] += qty
        
        # 锁仓模式：只保留数量相等的多空持仓
        filtered_positions = []
        for position in positions:
            symbol = position.get('symbol', '')
            if symbol in symbols_data:
                long_qty = symbols_data[symbol]['long']
                short_qty = symbols_data[symbol]['short']
                # 只有多空数量相等的才保留
                if long_qty > 0 and short_qty > 0 and abs(long_qty - short_qty) < 0.001:
                    filtered_positions.append(position)
        
        logger.info(f"📊 锁仓模式过滤: {len(positions)} -> {len(filtered_positions)}")
        return filtered_positions
    except Exception as e:
        logger.error(f"❌ 锁仓模式过滤失败: {e}")
        return positions

def filter_mixed_mode(positions):
    """混合模式过滤 - 新增函数"""
    try:
        # 混合模式：结合对冲和锁仓的逻辑
        hedge_positions = filter_hedge_mode(positions)
        lock_positions = filter_lock_mode(positions)
        
        # 合并结果，去重
        all_filtered = hedge_positions + lock_positions
        unique_positions = []
        seen = set()
        
        for position in all_filtered:
            position_key = f"{position.get('symbol', '')}_{position.get('p_side', '')}_{position.get('qty', '')}"
            if position_key not in seen:
                seen.add(position_key)
                unique_positions.append(position)
        
        logger.info(f"📊 混合模式过滤: {len(positions)} -> {len(unique_positions)}")
        return unique_positions
    except Exception as e:
        logger.error(f"❌ 混合模式过滤失败: {e}")
        return positions

def get_contract_fee_info(symbol, auth_token, user_info=None):
    """获取合约费用信息 - 新增函数，专门用于费用冻结计算"""
    try:
        url = "http://152.32.171.210:9000/spot-client/futureContract/instrument/contractInfo"
        
        # 使用从登录获取的认证信息
        if user_info:
            device_id = user_info.get('device_id', '')
            device_uuid = user_info.get('device_uuid', '')
            refresh_token = user_info.get('refresh_token', '')
            
            # 确保所有必要字段都存在
            if not device_id or not device_uuid or not refresh_token:
                logger.error("❌ user_info中缺少必要的认证信息")
                logger.error(f"device_id: {device_id}")
                logger.error(f"device_uuid: {device_uuid}")
                logger.error(f"refresh_token: {refresh_token[:50] if refresh_token else 'None'}")
                return None
        else:
            logger.error("❌ 未提供user_info，无法获取合约费用信息")
            return None
        
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': auth_token,  # 直接使用完整的Authorization头
            'byplatform': 'android',
            'device-id': device_id,
            'device-uuid': device_uuid,
            'host': 'dev.gapi-futures-order.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': refresh_token,
            'sign': '26CD37DFCE25B476E106009C9FB73D94',
            'timestamp': str(int(datetime.now().timestamp() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        data = {"symbols": symbol}
        
        logger.info(f"🔄 调用合约费用信息API，标的: {symbol}, token: {auth_token[:50]}...")
        logger.info(f"📱 Device-ID: {device_id}")
        logger.info(f"📱 Device-UUID: {device_uuid}")
        
        response = requests.post(url, headers=headers, json=data, timeout=10)
        response.raise_for_status()
        
        result = response.json()
        logger.info(f"✅ 合约费用信息获取成功: {symbol}")
        return result
        
    except Exception as e:
        logger.error(f"❌ 获取合约费用信息失败: {e}")
        return None

def get_symbol_currency_from_orders(symbol, orders_by_symbol):
    """从挂单数据中获取标的的币种信息"""
    try:
        logger.info(f"�� 开始获取标的 {symbol} 的币种信息...")
        
        # 方法1：从挂单数据中查找币种信息
        if orders_by_symbol and symbol in orders_by_symbol:
            # 这里需要根据实际的数据结构获取币种
            # 假设币种信息存储在某个地方
            logger.info(f"�� 在挂单数据中找到标的 {symbol}")
        
        # 方法2：调用合约信息API获取币种（推荐）
        try:
            # 使用现有的合约信息API获取币种
            contract_data = get_contract_info(symbol, auth_token, user_info)
            if contract_data and contract_data.get('code') == 200 and contract_data.get('data'):
                contract = contract_data['data'][0]
                
                # 尝试从多个字段获取币种信息
                currency_fields = [
                    'currency',           # 最直接的字段
                    'quoteCurrency',      # 报价币种  
                    'baseCurrency',       # 基础币种
                    'settlementCurrency', # 结算币种
                    'marginalCurrency',   # 保证金币种
                ]
                
                for field in currency_fields:
                    currency = contract.get(field, '').strip().upper()
                    if currency and currency != '':
                        logger.info(f"✅ 从合约数据字段 '{field}' 提取到币种: {currency}")
                        return currency
                
                # 如果没有直接的币种字段，尝试从Symbol推断
                if symbol.startswith('HSI'):
                    logger.info(f"✅ 从Symbol前缀推断币种: {symbol} → HKD")
                    return 'HKD'
                elif symbol.startswith('FVS'):
                    logger.info(f"✅ 从Symbol前缀推断币种: {symbol} → EUR") 
                    return 'EUR'
                elif symbol.startswith('NK'):
                    logger.info(f"✅ 从Symbol前缀推断币种: {symbol} → JPY")
                    return 'JPY'
                elif symbol.startswith('GC'):
                    logger.info(f"✅ 从Symbol前缀推断币种: {symbol} → USD")
                    return 'USD'
                
        except Exception as contract_error:
            logger.warning(f"⚠️ 调用合约信息API失败: {contract_error}")
        
        # 方法3：使用默认币种映射
        default_currency_map = {
            'HSI': 'HKD',
            'FVS': 'EUR', 
            'NK': 'JPY',
            'GC': 'USD',
            'UCH': 'USD'
        }
        
        for prefix, currency in default_currency_map.items():
            if symbol.startswith(prefix):
                logger.info(f"✅ 使用默认币种映射: {symbol} → {currency}")
                return currency
        
        logger.warning(f"⚠️ 未找到标的 {symbol} 的币种信息，使用默认币种: USD")
        return 'USD'  # 默认币种
        
    except Exception as e:
        logger.error(f"❌ 获取标的 {symbol} 币种信息失败: {e}")
        return 'USD'  # 出错时返回USD

def convert_currency_to_usd(amount, from_currency):
    """将指定币种转换为USD"""
    try:
        if from_currency == 'USD':
            logger.info(f"💵 USD币种，无需转换: {amount}")
            return amount
        
        logger.info(f"�� 开始币种转换: {amount} {from_currency} → USD")
        
        # 方法1：调用现有的汇率转换API
        try:
            url = f"http://localhost:5001/api/exchange-rate/{from_currency}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success') and result.get('data'):
                    rate = float(result['data']['rate'])
                    usd_amount = amount * rate
                    logger.info(f"✅ 币种转换成功: {amount} {from_currency} × {rate} = {usd_amount:.8f} USD")
                    return usd_amount
                else:
                    raise Exception(f"汇率API返回异常: {result}")
            else:
                raise Exception(f"汇率API调用失败: {response.status_code}")
                
        except Exception as api_error:
            logger.warning(f"⚠️ 汇率API调用失败，使用备用汇率: {api_error}")
        
        # 方法2：使用备用汇率（当API调用失败时）
        backup_rates = {
            'EUR': 1.1658,
            'HKD': 0.1274,
            'CNH': 0.1381,
            'SGD': 0.7419,
            'JPY': 0.0067,
            'GBP': 1.2856,
            'AUD': 0.6589,
            'CAD': 0.7321
        }
        
        backup_rate = backup_rates.get(from_currency.upper(), 1.0)
        usd_amount = amount * backup_rate
        logger.info(f" 使用备用汇率: {amount} {from_currency} × {backup_rate} = {usd_amount:.8f} USD")
        return usd_amount
        
    except Exception as e:
        logger.error(f"❌ 币种转换失败 {from_currency} → USD: {e}")
        # 转换失败时返回原始金额，避免计算中断
        return amount

def calculate_fee_freeze_for_symbols(positions, user_info, orders_by_symbol=None):
    """计算标的的费用冻结 - 新增函数，支持币种转换"""
    try:
        auth_token = user_info.get('authorization', '')
        if not auth_token:
            logger.error("❌ 未获取到有效的token")
            return {'total_fee_freeze': 0, 'symbols_detail': []}
        
        # 基于在途数据计算费用冻结，而不是基于持仓数据
        if not orders_by_symbol:
            logger.warning("⚠️ 没有在途数据，费用冻结为0")
            return {'total_fee_freeze': 0, 'symbols_detail': []}
        
        logger.info(f"🔍 基于在途数据计算费用冻结: {orders_by_symbol}")
        logger.info(f"🔄 开始币种转换和费用累加计算...")
        
        total_fee_freeze = 0  # 这个变量现在存储的是USD金额
        symbols_detail = []
        
        # 为每个有在途数据的标的计算费用冻结
        for symbol, pending_data in orders_by_symbol.items():
            long_pending = pending_data.get('long', 0)
            short_pending = pending_data.get('short', 0)
            
            # 只要有在途数据就计算费用冻结
            if long_pending > 0 or short_pending > 0:
                try:
                    # 调用合约费用信息接口
                    contract_data = get_contract_fee_info(symbol, auth_token, user_info)
                    
                    if contract_data and contract_data.get('code') == 200 and contract_data.get('data'):
                        contract = contract_data['data'][0]
                        
                        # 计算每手手续费
                        commission = float(contract.get('commission', 0))
                        platform_fee = float(contract.get('platformFee', 0))
                        exchange_fee = float(contract.get('exchangeFee', 0))
                        regulatory_fee = float(contract.get('regulatoryFee', 0))
                        
                        per_lot_fee = commission + platform_fee + exchange_fee + regulatory_fee
                        
                        # 使用max逻辑：分别计算多头和空头的费用冻结，然后取较大值
                        long_fee_freeze = long_pending * per_lot_fee
                        short_fee_freeze = short_pending * per_lot_fee
                        symbol_fee_freeze = max(long_fee_freeze, short_fee_freeze)
                        
                        # �� 币种转换：将费用转换为USD后再累加
                        logger.info(f"💰 开始处理标的 {symbol} 的费用冻结...")
                        
                        # 获取标的的币种信息
                        symbol_currency = get_symbol_currency_from_orders(symbol, orders_by_symbol)
                        logger.info(f"�� 标的 {symbol} 的币种: {symbol_currency}")
                        
                        if symbol_currency and symbol_currency != 'USD':
                            # 非USD币种，需要转换为USD
                            try:
                                # 调用汇率转换API
                                usd_fee_freeze = convert_currency_to_usd(symbol_fee_freeze, symbol_currency)
                                total_fee_freeze += usd_fee_freeze
                                logger.info(f"✅ 币种转换完成: {symbol_fee_freeze} {symbol_currency} → {usd_fee_freeze} USD")
                                logger.info(f"�� 累加后总费用冻结: {total_fee_freeze:.8f} USD")
                            except Exception as e:
                                logger.warning(f"⚠️ {symbol} 币种转换失败，使用原始金额: {e}")
                                total_fee_freeze += symbol_fee_freeze
                                logger.info(f"📊 使用原始金额累加，总费用冻结: {total_fee_freeze:.8f}")
                        else:
                            # USD币种，直接累加
                            total_fee_freeze += symbol_fee_freeze
                            logger.info(f"💵 {symbol}: {symbol_fee_freeze} USD (无需转换)")
                            logger.info(f"�� 累加后总费用冻结: {total_fee_freeze:.8f} USD")
                        
                        # �� 在symbols_detail中添加币种信息
                        symbols_detail.append({
                            'symbol': symbol,
                            'quantity': max(long_pending, short_pending),
                            'per_lot_fee': per_lot_fee,
                            'fee_freeze': symbol_fee_freeze,
                            'commission': commission,
                            'platform_fee': platform_fee,
                            'exchange_fee': exchange_fee,
                            'regulatory_fee': regulatory_fee,
                            'long_pending': long_pending,
                            'short_pending': short_pending,
                            'currency': symbol_currency,  # 🆕 新增：币种字段
                            'fee_freeze_usd': usd_fee_freeze if symbol_currency != 'USD' else symbol_fee_freeze  # 🆕 新增：USD费用
                        })
                        
                        logger.info(f"💰 {symbol}: 多头在途={long_pending}, 空头在途={short_pending}, 每手费用={per_lot_fee}")
                        logger.info(f"   多头费用冻结: {long_fee_freeze}, 空头费用冻结: {short_fee_freeze}")
                        logger.info(f"   最终费用冻结(取较大值): {symbol_fee_freeze} {symbol_currency}")
                        if symbol_currency != 'USD':
                            logger.info(f"   转换为USD: {usd_fee_freeze} USD")
                    else:
                        logger.warning(f"⚠️ {symbol}: 合约费用信息获取失败")
                        
                except Exception as e:
                    logger.error(f"❌ {symbol} 费用计算失败: {e}")
            else:
                logger.info(f"�� {symbol}: 无在途数据，跳过费用冻结计算")
        
        logger.info(f"�� 费用冻结计算完成: 总冻结(USD)={total_fee_freeze:.8f}, 处理标的数={len(symbols_detail)}")
        return {
            'total_fee_freeze': total_fee_freeze,  # 现在返回的是USD金额
            'symbols_detail': symbols_detail
        }
        
    except Exception as e:
        logger.error(f"❌ 计算费用冻结失败: {e}")
        return {'total_fee_freeze': 0, 'symbols_detail': []}

# 新增：获取持仓详细盈亏数据接口
@app.route('/api/position-realized-profit-loss', methods=['POST'])
def get_position_realized_profit_loss():
    """获取持仓的详细实现盈亏数据"""
    try:
        data = request.json
        symbol = data.get('symbol')
        
        if not symbol:
            return jsonify({
                'success': False,
                'message': '缺少标的参数'
            }), 400
        
        logger.info(f"🔄 获取 {symbol} 的详细盈亏数据")
        
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({
                'success': False,
                'message': '获取token失败'
            }), 500
        
        # 调用盈亏明细接口
        try:
            token = user_info.get('authorization') # 这里已经包含 'Bearer ' 前缀
            device_id = user_info.get('device_id')
            device_uuid = user_info.get('device_uuid')
            refresh_token = user_info.get('refresh_token')
            
            url = "http://192.168.110.81:9080/api/v1/futures-contract/asset/profit-loss-detail-list"
            headers = {
                "Authorization": token,  # 直接使用，不要再添加 Bearer 前缀
                "device-id": device_id,
                "device-uuid": device_uuid,
                "refresh-token": refresh_token,
                "sign": "7A3FF1A2E52BC79CC0C92A38968BE8D5",
                "timestamp": str(int(time.time() * 1000)),
                "Content-Type": "application/json; charset=UTF-8",
                "AppVersionName": "2.8.700",
                "byplatform": "android",
                "host": "dev.gapi-futures-contract.biya.in",
                "Machine": "samsung-SM-S9010,14,o",
                "User-Agent": "android(14)"
            }
            
            payload = {"symbol": symbol}
            params = {
                "lang": "zh-cn",
                "language": "zh-cn"
            }
            
            logger.info(f"📊 请求盈亏明细: {url}")
            logger.info(f"📋 请求参数: {payload}")
            
            response = requests.post(url, json=payload, headers=headers, params=params, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"� 盈亏明细API响应: {result}")
                if result.get('code') == 200 and result.get('data'):
                    # 处理盈亏明细数据
                    records = result['data']
                    total_realized = 0
                    processed_records = []
                    
                    for record in records:
                        # 后端换字段名了将当前代码注释使用新字段名realized_with_fee（含费的）作为实现盈亏数据进行计算，realized = float(record.get('realized', 0)) if record.get('realized') else 0
                        realized = float(record.get('realized_with_fee', 0)) if record.get('realized_with_fee') else 0
                        total_realized += realized
                        
                        # 格式化交易记录
                        processed_record = {
                            'id': record.get('id'),
                            'created_at': record.get('created_at'),
                            'quantity': record.get('quantity'),
                            'price': record.get('price'),
                            'operation': record.get('operation'),
                            'gain_loss_type': record.get('gain_loss_type'),
                            'gain_loss_amount': record.get('gain_loss_amount'),
                            'realized': realized,
                            'income_rate': record.get('income_rate'),
                            'symbol_name': record.get('symbol_name'),
                            'multiplier': record.get('multiplier')
                        }
                        processed_records.append(processed_record)
                    
                    logger.info(f"✅ {symbol} 盈亏明细获取成功，总实现盈亏: {total_realized}，记录数: {len(processed_records)}")
                    
                    return jsonify({
                        'success': True,
                        'data': {
                            'symbol': symbol,
                            'total_realized': total_realized,
                            'records': processed_records,
                            'records_count': len(processed_records)
                        }
                    })
                else:
                    logger.warning(f"⚠️ {symbol} 盈亏明细接口返回异常: {result}")
                    return jsonify({
                        'success': False,
                        'message': f"接口返回异常: {result.get('msg', '未知错误')}"
                    }), 500
            else:
                logger.error(f"❌ {symbol} 盈亏明细接口调用失败: {response.status_code}")
                return jsonify({
                    'success': False,
                    'message': f"接口调用失败: {response.status_code}"
                }), 500
                
        except Exception as api_error:
            logger.error(f"❌ 调用盈亏明细接口失败: {api_error}")
            return jsonify({
                'success': False,
                'message': f"接口调用失败: {str(api_error)}"
            }), 500
            
    except Exception as e:
        logger.error(f"❌ 获取持仓详细盈亏数据失败: {e}")
        return jsonify({
            'success': False,
            'message': f"服务器错误: {str(e)}"
        }), 500

@app.route('/api/bill-list', methods=['POST'])
def get_bill_list():
    """获取账单列表数据接口"""
    try:
        logger.info("🔄 收到账单列表数据请求")
        
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({
                "success": False,
                "message": "获取token失败",
                "data": [],
                "total_summary": {
                    "total_amount": 0,
                    "gain_amount": 0,
                    "trade_amount": 0,
                    "total_count": 0
                }
            }), 500
        
        auth_token = user_info.get('authorization', '')
        if not auth_token:
            return jsonify({
                "success": False,
                "message": "未获取到有效的token",
                "data": [],
                "total_summary": {
                    "total_amount": 0,
                    "gain_amount": 0,
                    "trade_amount": 0,
                    "total_count": 0
                }
            }), 500
        
        logger.info(f"✅ 使用token管理器获取认证信息进行账单查询")
        
        # 获取请求参数
        request_data = request.get_json() or {}
        page = request_data.get('page', 1)
        page_size = request_data.get('page_size', 20)
        cause = request_data.get('cause', '')
        st_timestamp = request_data.get('st_timestamp', 0)
        et_timestamp = request_data.get('et_timestamp', 0)
        
        logger.info(f"📊 请求参数: page={page}, page_size={page_size}, cause='{cause}'")
        
        # 调用账单接口获取数据
        try:
            bill_data = call_bill_list_api(user_info, page, page_size, cause, st_timestamp, et_timestamp)
            
            if bill_data and bill_data.get('success'):
                logger.info(f"✅ 账单数据获取成功，数量: {len(bill_data.get('data', []))}")
                
                # 如果需要全部数据统计（用于对账），获取所有数据
                if request_data.get('need_total_summary', True):
                    logger.info("🔄 获取全部账单数据用于统计...")
                    total_summary = get_bill_total_summary(user_info, cause, st_timestamp, et_timestamp)
                    
                    # 新增：获取增强的分页信息
                    pagination_info = get_enhanced_pagination_info(user_info, cause, st_timestamp, et_timestamp, page, page_size)
                else:
                    total_summary = {
                        "total_amount": 0,
                        "gain_amount": 0,
                        "trade_amount": 0,
                        "total_count": 0
                    }
                    pagination_info = {
                        "current_page": page,
                        "page_size": page_size,
                        "total_pages": 1,
                        "total_records": len(bill_data.get('data', [])),
                        "has_next": False,
                        "has_prev": page > 1
                    }
                
                return jsonify({
                    "success": True,
                    "message": "账单数据获取成功",
                    "data": bill_data.get('data', []),
                    "page": page,
                    "page_size": page_size,
                    "total_summary": total_summary,
                    # 新增字段：增强的分页和统计信息
                    "pagination_info": pagination_info,
                    "enhanced_summary": {
                        **total_summary,
                        "current_page_count": len(bill_data.get('data', [])),
                        "filter_applied": cause,
                        "time_range": {
                            "start": st_timestamp,
                            "end": et_timestamp
                        }
                    }
                })
            else:
                error_msg = bill_data.get('message', '账单接口调用失败') if bill_data else '账单接口调用失败'
                logger.error(f"❌ 账单数据获取失败: {error_msg}")
                return jsonify({
                    "success": False,
                    "message": error_msg,
                    "data": [],
                    "total_summary": {
                        "total_amount": 0,
                        "gain_amount": 0,
                        "trade_amount": 0,
                        "total_count": 0
                    }
                }), 500
                
        except Exception as api_error:
            logger.error(f"❌ 调用账单接口异常: {api_error}")
            return jsonify({
                "success": False,
                "message": f"账单接口调用异常: {str(api_error)}",
                "data": [],
                "total_summary": {
                    "total_amount": 0,
                    "gain_amount": 0,
                    "trade_amount": 0,
                    "total_count": 0
                }
            }), 500
            
    except Exception as e:
        logger.error(f"❌ 账单列表接口异常: {e}")
        logger.error(f"❌ 异常详情: {traceback.format_exc()}")
        return jsonify({
            "success": False,
            "message": f"服务器错误: {str(e)}",
            "data": [],
            "total_summary": {
                "total_amount": 0,
                "gain_amount": 0,
                "trade_amount": 0,
                "total_count": 0
            }
        }), 500

def call_bill_list_api(user_info, page=1, page_size=20, cause='', st_timestamp=0, et_timestamp=0):
    """调用外部账单列表接口"""
    try:
        logger.info(f"🔄 调用外部账单接口，页码: {page}, 页大小: {page_size}")
        
        # 构建请求头
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': user_info.get('authorization', ''),  # 修复：直接使用，不重复添加Bearer
            'byplatform': 'android',
            'device-id': str(user_info.get('device_id', '')),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': 'dev.gapi-futures-contract.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh_token', ''),
            'sign': 'E4F0F2F356C2471559EE09033BC1AE20',  # 使用curl中的sign值
            'timestamp': str(int(time.time() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        # 构建请求数据
        data = {
            "st_timestamp": st_timestamp,
            "page": page,
            "cause": cause,
            "currency": None,
            "et_timestamp": et_timestamp,
            "page_size": page_size
        }
        
        # API URL
        url = "http://192.168.110.81:9080/api/v1/futures-contract/asset/bill-list?lang=zh-cn&language=zh-cn"
        
        logger.info(f"📡 请求URL: {url}")
        logger.info(f"📊 请求数据: {data}")
        
        # 发送请求
        response = requests.post(url, headers=headers, json=data, timeout=30)
        
        logger.info(f"📈 响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            try:
                result = response.json()
                logger.info(f"📋 响应解析成功，code: {result.get('code')}")
                
                if result.get('code') == 200:
                    bill_list = result.get('data', [])
                    logger.info(f"✅ 账单数据获取成功，条数: {len(bill_list)}")
                    
                    # 格式化账单数据
                    formatted_bills = []
                    for bill in bill_list:
                        # 解析订单类型（从oid字段提取）
                        oid = bill.get('oid', '')
                        order_type = 'UNKNOWN'
                        if 'MKT' in oid:
                            order_type = 'MKT'
                        elif 'LMT' in oid:
                            order_type = 'LMT'
                        elif 'STP' in oid:
                            order_type = 'STP'
                            
                        # 获取原始金额和货币
                        original_amount = float(bill.get('amount', '0'))
                        original_currency = bill.get('currency', '').upper()
                        
                        # 计算USD金额
                        amount_usd = original_amount
                        conversion_rate = 1.0
                        
                        try:
                            if original_currency and original_currency != 'USD':
                                # 需要转换为USD
                                rate_data = get_real_time_exchange_rate(original_currency)
                                conversion_rate = rate_data['rate']
                                amount_usd = original_amount * conversion_rate
                                logger.debug(f"💱 币种转换: {original_amount} {original_currency} -> {amount_usd:.8f} USD (汇率: {conversion_rate})")
                            else:
                                logger.debug(f"💵 原本为USD，无需转换: {original_amount}")
                        except Exception as conversion_error:
                            logger.warning(f"⚠️ 汇率转换失败 {original_currency} -> USD: {conversion_error}, 使用原始金额")
                            amount_usd = original_amount
                            conversion_rate = 1.0
                            
                        formatted_bill = {
                            'currency': bill.get('currency', ''),
                            'pid': bill.get('pid', ''),
                            'oid': bill.get('oid', ''),
                            'symbol': bill.get('symbol', ''),
                            'symbol_name': bill.get('symbol_name', ''),
                            'symbol_name_en': bill.get('symbol_name_en', ''),
                            'p_side': bill.get('p_side', ''),
                            'amount': bill.get('amount', '0'),
                            'amount_usd': round(amount_usd, 8),  # 新增USD金额字段
                            'conversion_rate': conversion_rate,  # 新增转换汇率字段（用于调试）
                            'cause': bill.get('cause', ''),
                            'created_at': bill.get('created_at', 0),
                            'created_time': bill.get('created_time', ''),
                            'order_type': order_type,
                            'is_treasury': bill.get('is_treasury', False)
                        }
                        formatted_bills.append(formatted_bill)
                    
                    return {
                        "success": True,
                        "data": formatted_bills,
                        "message": "账单数据获取成功"
                    }
                else:
                    error_msg = result.get('msg', '账单接口返回错误')
                    logger.error(f"❌ 账单接口返回错误: {error_msg}")
                    return {
                        "success": False,
                        "message": error_msg,
                        "data": []
                    }
                    
            except json.JSONDecodeError as json_error:
                logger.error(f"❌ JSON解析失败: {json_error}")
                logger.error(f"❌ 响应内容: {response.text[:500]}")
                return {
                    "success": False,
                    "message": "响应数据格式错误",
                    "data": []
                }
        else:
            logger.error(f"❌ 账单接口请求失败，状态码: {response.status_code}")
            logger.error(f"❌ 响应内容: {response.text[:500]}")
            return {
                "success": False,
                "message": f"账单接口请求失败，状态码: {response.status_code}",
                "data": []
            }
            
    except requests.exceptions.Timeout:
        logger.error("❌ 账单接口请求超时")
        return {
            "success": False,
            "message": "账单接口请求超时",
            "data": []
        }
    except requests.exceptions.ConnectionError:
        logger.error("❌ 账单接口连接失败")
        return {
            "success": False,
            "message": "账单接口连接失败",
            "data": []
        }
    except Exception as e:
        logger.error(f"❌ 账单接口调用异常: {e}")
        logger.error(f"❌ 异常详情: {traceback.format_exc()}")
        return {
            "success": False,
            "message": f"账单接口调用异常: {str(e)}",
            "data": []
        }

def get_bill_total_summary(user_info, cause='', st_timestamp=0, et_timestamp=0):
    """获取所有账单的总计信息（用于对账）"""
    try:
        logger.info("🔄 开始获取所有账单数据用于统计...")
        
        all_bills = []
        page = 1
        page_size = 100  # 使用较大的页面大小提高效率
        max_pages = 50   # 设置最大页数限制，避免无限循环
        
        while page <= max_pages:
            logger.info(f"📊 获取第 {page} 页账单数据...")
            
            bill_data = call_bill_list_api(user_info, page, page_size, cause, st_timestamp, et_timestamp)
            
            if not bill_data or not bill_data.get('success'):
                logger.warning(f"⚠️ 第 {page} 页数据获取失败，停止统计")
                break
                
            current_bills = bill_data.get('data', [])
            if not current_bills:
                logger.info(f"📄 第 {page} 页无数据，统计完成")
                break
                
            all_bills.extend(current_bills)
            logger.info(f"✅ 第 {page} 页获取 {len(current_bills)} 条数据，累计 {len(all_bills)} 条")
            
            # 如果当前页数据少于页面大小，说明已经是最后一页
            if len(current_bills) < page_size:
                logger.info(f"📄 第 {page} 页数据量 ({len(current_bills)}) < 页面大小 ({page_size})，统计完成")
                break
                
            page += 1
            
            # 添加短暂延迟，避免请求过于频繁
            time.sleep(0.1)
        
        # 计算统计信息
        total_amount = 0
        gain_amount = 0
        trade_amount = 0
        total_count = len(all_bills)
        
        for bill in all_bills:
            # 使用转换后的USD金额进行统计（如果存在），否则使用原始金额
            if 'amount_usd' in bill:
                amount = float(bill.get('amount_usd', 0))
                logger.debug(f"📊 使用USD金额统计: {amount} (原始: {bill.get('amount', 0)} {bill.get('currency', '')})")
            else:
                amount = float(bill.get('amount', 0))
                logger.debug(f"📊 使用原始金额统计: {amount}")
                
            bill_cause = bill.get('cause', '')
            
            total_amount += amount
            
            if bill_cause == 'GAIN':
                gain_amount += amount
            elif bill_cause == 'TRADE':
                trade_amount += amount
        
        summary = {
            "total_amount": round(total_amount, 8),
            "gain_amount": round(gain_amount, 8),
            "trade_amount": round(trade_amount, 8),
            "total_count": total_count
        }
        
        logger.info(f"📊 统计完成 (基于USD金额):")
        logger.info(f"   总账单数: {total_count}")
        logger.info(f"   总金额(USD): {summary['total_amount']}")
        logger.info(f"   盈亏金额(USD): {summary['gain_amount']}")
        logger.info(f"   手续费金额(USD): {summary['trade_amount']}")
        
        return summary
        
    except Exception as e:
        logger.error(f"❌ 获取账单统计信息失败: {e}")
        logger.error(f"❌ 异常详情: {traceback.format_exc()}")
        return {
            "total_amount": 0,
            "gain_amount": 0,
            "trade_amount": 0,
            "total_count": 0
        }

def get_enhanced_pagination_info(user_info, cause='', st_timestamp=0, et_timestamp=0, current_page=1, page_size=20):
    """获取增强的分页信息（新增功能，不影响现有功能）"""
    try:
        logger.info("🔄 获取增强分页信息...")
        
        # 高效获取总记录数：只请求第一页小量数据来估算
        sample_data = call_bill_list_api(user_info, 1, 1, cause, st_timestamp, et_timestamp)
        
        if not sample_data or not sample_data.get('success'):
            logger.warning("⚠️ 无法获取样本数据，使用默认分页信息")
            return {
                "current_page": current_page,
                "page_size": page_size,
                "total_pages": 1,
                "total_records": 0,
                "has_next": False,
                "has_prev": current_page > 1,
                "estimation_method": "default"
            }
        
        # 通过多页采样估算总数（性能优化方法）
        total_records = estimate_total_records(user_info, cause, st_timestamp, et_timestamp, page_size)
        
        # 计算分页信息
        total_pages = max(1, (total_records + page_size - 1) // page_size)  # 向上取整
        has_next = current_page < total_pages
        has_prev = current_page > 1
        
        pagination_info = {
            "current_page": current_page,
            "page_size": page_size,
            "total_pages": total_pages,
            "total_records": total_records,
            "has_next": has_next,
            "has_prev": has_prev,
            "start_record": (current_page - 1) * page_size + 1,
            "end_record": min(current_page * page_size, total_records),
            "estimation_method": "smart_sampling"
        }
        
        logger.info(f"📊 分页信息: 第{current_page}页/共{total_pages}页, 总记录{total_records}条")
        return pagination_info
        
    except Exception as e:
        logger.error(f"❌ 获取增强分页信息失败: {e}")
        # 返回安全的默认值
        return {
            "current_page": current_page,
            "page_size": page_size,
            "total_pages": 1,
            "total_records": 0,
            "has_next": False,
            "has_prev": current_page > 1,
            "estimation_method": "error_fallback"
        }

def estimate_total_records(user_info, cause='', st_timestamp=0, et_timestamp=0, page_size=20):
    """智能估算总记录数（性能优化，避免获取所有数据）"""
    try:
        # 策略：检查前几页的数据量来估算总数
        max_check_pages = 3  # 最多检查3页
        total_found = 0
        
        for page in range(1, max_check_pages + 1):
            bill_data = call_bill_list_api(user_info, page, page_size, cause, st_timestamp, et_timestamp)
            
            if not bill_data or not bill_data.get('success'):
                break
                
            current_bills = bill_data.get('data', [])
            total_found += len(current_bills)
            
            # 如果当前页数据少于页面大小，说明这是最后一页
            if len(current_bills) < page_size:
                logger.info(f"📊 准确计数: 检查了{page}页，总计{total_found}条记录")
                return total_found
        
        # 如果检查了max_check_pages页都是满的，进行估算
        if total_found == max_check_pages * page_size:
            # 使用二分法快速定位总页数（高级优化）
            estimated_total = binary_search_total_records(user_info, cause, st_timestamp, et_timestamp, page_size)
            logger.info(f"📊 智能估算: 总计约{estimated_total}条记录")
            return estimated_total
        
        return total_found
        
    except Exception as e:
        logger.error(f"❌ 估算总记录数失败: {e}")
        return 0

def binary_search_total_records(user_info, cause='', st_timestamp=0, et_timestamp=0, page_size=20):
    """使用二分法快速估算总记录数（高性能方法）"""
    try:
        # 二分法查找最后一页
        left, right = 1, 100  # 假设不会超过100页
        last_valid_page = 1
        
        while left <= right:
            mid = (left + right) // 2
            bill_data = call_bill_list_api(user_info, mid, page_size, cause, st_timestamp, et_timestamp)
            
            if bill_data and bill_data.get('success') and bill_data.get('data'):
                current_bills = bill_data.get('data', [])
                last_valid_page = mid
                
                if len(current_bills) < page_size:
                    # 找到了最后一页
                    total_records = (mid - 1) * page_size + len(current_bills)
                    logger.info(f"🎯 二分法精确定位: 第{mid}页是最后一页，总计{total_records}条")
                    return total_records
                else:
                    # 还有更多页
                    left = mid + 1
            else:
                # 这一页没有数据，往前找
                right = mid - 1
        
        # 保守估算
        estimated = last_valid_page * page_size
        logger.info(f"📊 二分法保守估算: 至少{estimated}条记录")
        return estimated
        
    except Exception as e:
        logger.error(f"❌ 二分法估算失败: {e}")
        return page_size  # 返回一个安全的最小值

@app.route('/api/history-positions', methods=['POST'])
def get_history_positions():
    """获取历史仓位数据接口（新增功能，不影响现有接口）"""
    try:
        logger.info("🔄 收到历史仓位数据请求")
        
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({
                "success": False,
                "message": "获取token失败",
                "data": []
            }), 500
        
        auth_token = user_info.get('authorization', '')
        if not auth_token:
            return jsonify({
                "success": False,
                "message": "未获取到有效的token",
                "data": []
            }), 500
        
        logger.info(f"✅ 使用token管理器获取认证信息: {auth_token[:50]}...")
        
        # 获取请求参数
        request_data = request.get_json() or {}
        page = request_data.get('page', 1)
        page_size = request_data.get('page_size', 20)
        symbol = request_data.get('symbol', '')
        p_side = request_data.get('p_side', '')
        close_status = request_data.get('close_status', '')
        st_timestamp = request_data.get('st_timestamp', 0)
        et_timestamp = request_data.get('et_timestamp', 0)
        
        logger.info(f"📊 历史仓位请求参数: page={page}, symbol={symbol}, p_side={p_side}")
        
        # 调用历史仓位接口获取数据
        try:
            history_data = call_history_positions_api(
                user_info, page, page_size, symbol, p_side, 
                close_status, st_timestamp, et_timestamp
            )
            
            if history_data and history_data.get('success'):
                logger.info(f"✅ 历史仓位数据获取成功，数量: {len(history_data.get('data', []))}")
                
                # 格式化历史仓位数据
                formatted_data = format_history_positions_data(history_data.get('data', []))
                
                return jsonify({
                    "success": True,
                    "message": "历史仓位数据获取成功",
                    "data": formatted_data,
                    "page": page,
                    "page_size": page_size,
                    "total_count": len(formatted_data)
                })
            else:
                error_msg = history_data.get('message', '历史仓位接口调用失败') if history_data else '历史仓位接口调用失败'
                logger.error(f"❌ 历史仓位数据获取失败: {error_msg}")
                return jsonify({
                    "success": False,
                    "message": error_msg,
                    "data": []
                }), 500
                
        except Exception as api_error:
            logger.error(f"❌ 调用历史仓位接口异常: {api_error}")
            return jsonify({
                "success": False,
                "message": f"历史仓位接口调用异常: {str(api_error)}",
                "data": []
            }), 500
            
    except Exception as e:
        logger.error(f"❌ 历史仓位接口异常: {e}")
        return jsonify({
            "success": False,
            "message": f"服务器错误: {str(e)}",
            "data": []
        }), 500

def call_history_positions_api(user_info, page=1, page_size=20, symbol='', p_side='', close_status='', st_timestamp=0, et_timestamp=0):
    """调用外部历史仓位接口"""
    try:
        logger.info(f"🔄 调用历史仓位接口，页码: {page}, 标的: {symbol}")
        
        # 构建请求头（复用现有逻辑）
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': user_info.get('authorization', ''),
            'byplatform': 'android',
            'device-id': str(user_info.get('device_id', '')),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': 'dev.gapi-futures-contract.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh_token', ''),
            'sign': '3C59AD183D7E96DC3661AFAAF07E09AD',  # 使用curl中的sign值
            'timestamp': str(int(time.time() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        # 构建请求数据（按照curl中的参数结构）
        data = {
            "st_timestamp": st_timestamp,
            "close_status": close_status,
            "p_side": p_side,
            "symbol": symbol,
            "page": page,
            "category": "history",  # 关键差异：历史仓位
            "et_timestamp": et_timestamp,
            "page_size": page_size
        }
        
        # API URL（与当前持仓相同）
        url = "http://192.168.110.81:9080/api/v1/futures-contract/asset/get-position-list?lang=zh-cn&language=zh-cn"
        
        logger.info(f"📡 请求URL: {url}")
        logger.info(f"📊 请求数据: {data}")
        
        # 发送请求
        response = requests.post(url, headers=headers, json=data, timeout=30)
        
        logger.info(f"📈 响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            try:
                result = response.json()
                logger.info(f"📋 响应解析成功，code: {result.get('code')}")
                
                if result.get('code') == 200:
                    history_list = result.get('data', [])
                    logger.info(f"✅ 历史仓位数据获取成功，条数: {len(history_list)}")
                    
                    return {
                        "success": True,
                        "data": history_list,
                        "message": "历史仓位数据获取成功"
                    }
                else:
                    error_msg = result.get('msg', '历史仓位接口返回错误')
                    logger.error(f"❌ 历史仓位接口返回错误: {error_msg}")
                    return {
                        "success": False,
                        "message": error_msg,
                        "data": []
                    }
                    
            except json.JSONDecodeError as json_error:
                logger.error(f"❌ JSON解析失败: {json_error}")
                logger.error(f"❌ 响应内容: {response.text[:500]}")
                return {
                    "success": False,
                    "message": "响应数据格式错误",
                    "data": []
                }
        else:
            logger.error(f"❌ 历史仓位接口请求失败，状态码: {response.status_code}")
            logger.error(f"❌ 响应内容: {response.text[:500]}")
            return {
                "success": False,
                "message": f"历史仓位接口请求失败，状态码: {response.status_code}",
                "data": []
            }
            
    except requests.exceptions.Timeout:
        logger.error("❌ 历史仓位接口请求超时")
        return {
            "success": False,
            "message": "历史仓位接口请求超时",
            "data": []
        }
    except requests.exceptions.ConnectionError:
        logger.error("❌ 历史仓位接口连接失败")
        return {
            "success": False,
            "message": "历史仓位接口连接失败",
            "data": []
        }
    except Exception as e:
        logger.error(f"❌ 历史仓位接口调用异常: {e}")
        return {
            "success": False,
            "message": f"历史仓位接口调用异常: {str(e)}",
            "data": []
        }

def format_history_positions_data(raw_data):
    """格式化历史仓位数据，统一字段格式"""
    try:
        formatted_positions = []
        
        for position in raw_data:
            # 计算持仓天数
            created_at = position.get('created_at', '')
            updated_at = position.get('updated_at', '')
            holding_days = calculate_holding_days(created_at, updated_at)
            
            # 格式化数据
            formatted_position = {
                # 基础信息
                'user_id': position.get('user_id', ''),
                'position_id': position.get('position_id', ''),
                'symbol': position.get('symbol', ''),
                'symbol_name': position.get('symbol_name', ''),
                'symbol_name_en': position.get('symbol_name_en', ''),
                'currency': position.get('currency', ''),
                'multiplier': position.get('multiplier', ''),
                
                # 持仓信息
                'p_mode': position.get('p_mode', ''),
                'p_side': position.get('p_side', ''),
                'is_treasury': position.get('is_treasury', False),
                
                # 价格信息
                'open_price': float(position.get('open_price', 0)),
                'close_price': float(position.get('close_price', 0)),
                'close_qty': float(position.get('close_qty', 0)),
                
                # 盈亏信息（历史仓位特有）
                'income': float(position.get('income', 0)),
                'income_rate': float(position.get('income_rate', 0)),
                
                # 时间信息
                'created_at': created_at,
                'updated_at': updated_at,
                'open_time': format_datetime(created_at),
                'close_time': format_datetime(updated_at),
                'holding_days': holding_days,
                
                # 计算字段
                'price_change': float(position.get('close_price', 0)) - float(position.get('open_price', 0)),
                'total_value': float(position.get('close_qty', 0)) * float(position.get('multiplier', 1)) * float(position.get('close_price', 0))
            }
            
            formatted_positions.append(formatted_position)
        
        logger.info(f"✅ 历史仓位数据格式化完成，处理了 {len(formatted_positions)} 条记录")
        return formatted_positions
        
    except Exception as e:
        logger.error(f"❌ 格式化历史仓位数据失败: {e}")
        return raw_data

def calculate_holding_days(created_at, updated_at):
    """计算持仓天数"""
    try:
        if not created_at or not updated_at:
            return 0
            
        from datetime import datetime
        
        # 解析时间字符串
        start_time = datetime.strptime(created_at, "%Y-%m-%d %H:%M:%S")
        end_time = datetime.strptime(updated_at, "%Y-%m-%d %H:%M:%S")
        
        # 计算天数差
        delta = end_time - start_time
        return delta.days
        
    except Exception as e:
        logger.error(f"❌ 计算持仓天数失败: {e}")
        return 0

def format_datetime(datetime_str):
    """格式化时间显示"""
    try:
        if not datetime_str:
            return ""
            
        from datetime import datetime
        dt = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M:%S")
        return dt.strftime("%m/%d %H:%M")
        
    except Exception as e:
        logger.error(f"❌ 格式化时间失败: {e}")
        return datetime_str

@app.route('/api/history-profit-loss-detail', methods=['POST'])
def get_history_profit_loss_detail():
    """
    获取历史持仓盈亏明细
    参数: { "symbol": "GC2512" }
    """
    try:
        # 获取请求参数
        data = request.get_json()
        symbol = data.get('symbol', '')
        
        if not symbol:
            return jsonify({
                "success": False,
                "message": "缺少必要参数: symbol"
            })
        
        # 获取用户认证信息
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({
                "success": False, 
                "message": "用户未登录或令牌已过期"
            })
        
        logger.info(f"📊 获取历史盈亏明细 - 标的: {symbol}")
        
        # 调用外部API获取历史明细
        history_detail_data = call_history_profit_loss_detail_api(user_info, symbol)
        
        if history_detail_data and history_detail_data.get('code') == 200:
            data_list = history_detail_data.get('data', [])
            
            # 计算该标的的总实现盈亏
            total_realized = 0
            for record in data_list:
                realized = float(record.get('realized', 0))
                total_realized += realized
            
            logger.info(f"✅ 历史明细获取成功 - 标的: {symbol}, 记录数: {len(data_list)}, 总实现盈亏: {total_realized}")
            
            return jsonify({
                "success": True,
                "data": {
                    "symbol": symbol,
                    "records": data_list,
                    "total_realized": total_realized,
                    "record_count": len(data_list)
                }
            })
        else:
            error_msg = history_detail_data.get('msg', '未知错误') if history_detail_data else '接口调用失败'
            logger.error(f"❌ 历史明细获取失败 - 标的: {symbol}, 错误: {error_msg}")
            return jsonify({
                "success": False,
                "message": f"获取历史明细失败: {error_msg}"
            })
            
    except Exception as e:
        logger.error(f"❌ 历史盈亏明细接口异常: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"服务器内部错误: {str(e)}"
        })

def call_history_profit_loss_detail_api(user_info, symbol):
    """
    调用外部历史盈亏明细API
    """
    try:
        url = 'http://192.168.110.81:9080/api/v1/futures-contract/asset/profit-loss-detail-list'
        params = {
            'lang': 'zh-cn',
            'language': 'zh-cn'
        }
        
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': user_info.get('authorization', ''),
            'byplatform': 'android',
            'device-id': str(user_info.get('device_id', '')),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': 'dev.gapi-futures-contract.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh_token', ''),
            'sign': 'GENERATED_SIGN',  # 实际应用中需要生成正确的签名
            'timestamp': str(int(time.time() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        payload = {
            "symbol": symbol
        }
        
        logger.info(f"📡 调用历史明细API: {url}")
        logger.info(f"📋 请求参数: {payload}")
        
        response = requests.post(url, headers=headers, params=params, json=payload, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            logger.info(f"✅ 历史明细API调用成功: {symbol}")
            return result
        else:
            logger.error(f"❌ 历史明细API调用失败: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"❌ 调用历史明细API异常: {str(e)}")
        return None
# 🆕 币种转换相关功能
# Redis连接配置
REDIS_CONFIG = {
    'host': '192.168.110.81',
    'port': 16379,
    'password': 'biya1234',
    'db': 0,
    'decode_responses': True,
    'socket_timeout': 5,
    'socket_connect_timeout': 5
}

# 汇率数据键配置
EXCHANGE_RATE_HASH_KEY = 'common:currencies:dependencies:key:hash'
EXCHANGE_RATE_FIELD_KEY = 'fiat:currency:rate'

def get_redis_connection():
    """获取Redis连接"""
    try:
        redis_client = redis.Redis(**REDIS_CONFIG)
        # 测试连接
        redis_client.ping()
        return redis_client
    except redis.ConnectionError as e:
        raise Exception(f"Redis连接失败: {str(e)}")
    except Exception as e:
        raise Exception(f"Redis初始化失败: {str(e)}")

def get_all_exchange_rates():
    """从Redis获取所有汇率数据"""
    try:
        redis_client = get_redis_connection()
        
        # 从hash中获取汇率数据
        rate_data_str = redis_client.hget(EXCHANGE_RATE_HASH_KEY, EXCHANGE_RATE_FIELD_KEY)
        
        if not rate_data_str:
            raise Exception(f"Redis中未找到汇率数据，Key: {EXCHANGE_RATE_HASH_KEY}, Field: {EXCHANGE_RATE_FIELD_KEY}")
        
        # 解析JSON数据
        rate_data = json.loads(rate_data_str)
        
        logging.info(f"成功获取汇率数据，包含 {len(rate_data)} 个币种")
        return rate_data
        
    except json.JSONDecodeError as e:
        raise Exception(f"汇率数据JSON解析失败: {str(e)}")
    except Exception as e:
        raise Exception(f"获取汇率数据失败: {str(e)}")

def get_real_time_exchange_rate(currency):
    """获取指定币种的实时汇率"""
    try:
        # 获取所有汇率数据
        all_rates = get_all_exchange_rates()
        
        # 查找指定币种
        if currency not in all_rates:
            available_currencies = list(all_rates.keys())
            raise Exception(f"不支持的币种: {currency}，支持的币种: {available_currencies}")
        
        currency_data = all_rates[currency]
        rate = float(currency_data['price'])
        
        if rate <= 0:
            raise Exception(f"币种 {currency} 汇率数据异常: {rate}")
        
        return {
            'currency': currency,
            'name': currency_data.get('name', ''),
            'code': currency_data.get('code', currency),
            'rate': rate,
            'timestamp': datetime.now().isoformat(),
            'source': 'redis'
        }
        
    except Exception as e:
        raise Exception(f"获取币种 {currency} 汇率失败: {str(e)}")

@app.route('/api/exchange-rate/<currency>', methods=['GET'])
def get_exchange_rate(currency):
    """获取指定币种对USD的实时汇率"""
    try:
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({'success': False, 'message': '用户未登录'}), 401
        
        # 统一转换为大写
        currency = currency.upper()
        
        # 获取汇率数据
        rate_data = get_real_time_exchange_rate(currency)
        
        return jsonify({
            'success': True,
            'data': rate_data
        })
        
    except Exception as e:
        logging.error(f"获取汇率失败 {currency}: {str(e)}")
        return jsonify({
            'success': False, 
            'message': f'汇率获取失败: {str(e)}'
        }), 500

@app.route('/api/exchange-rates', methods=['GET'])
def get_all_exchange_rates_api():
    """获取所有支持的汇率"""
    try:
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({'success': False, 'message': '用户未登录'}), 401
        
        all_rates = get_all_exchange_rates()
        
        # 格式化返回数据
        formatted_rates = {}
        for currency, data in all_rates.items():
            formatted_rates[currency] = {
                'currency': currency,
                'name': data.get('name', ''),
                'code': data.get('code', currency),
                'rate': float(data['price']),
                'timestamp': datetime.now().isoformat()
            }
        
        return jsonify({
            'success': True,
            'data': formatted_rates,
            'total_currencies': len(formatted_rates)
        })
        
    except Exception as e:
        logging.error(f"获取所有汇率失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'获取汇率失败: {str(e)}'
        }), 500

@app.route('/api/convert-currency', methods=['POST'])
def convert_currency_api():
    """币种转换API"""
    try:
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({'success': False, 'message': '用户未登录'}), 401
        
        data = request.get_json()
        amount = float(data.get('amount', 0))
        from_currency = data.get('from_currency', '').upper()
        to_currency = data.get('to_currency', 'USD').upper()
        
        if amount <= 0:
            raise Exception("转换金额必须大于0")
        
        # 获取汇率数据
        if from_currency == to_currency:
            # 相同币种不需要转换
            converted_amount = amount
            exchange_rate = 1.0
        elif from_currency == 'USD':
            # 从USD转换到其他币种
            to_rate_data = get_real_time_exchange_rate(to_currency)
            exchange_rate = 1 / to_rate_data['rate']  # USD到其他币种需要取倒数
            converted_amount = amount * exchange_rate
        elif to_currency == 'USD':
            # 从其他币种转换到USD
            from_rate_data = get_real_time_exchange_rate(from_currency)
            exchange_rate = from_rate_data['rate']
            converted_amount = amount * exchange_rate
        else:
            # 两个非USD币种之间转换
            from_rate_data = get_real_time_exchange_rate(from_currency)
            to_rate_data = get_real_time_exchange_rate(to_currency)
            # 先转换到USD，再转换到目标币种
            usd_amount = amount * from_rate_data['rate']
            exchange_rate = from_rate_data['rate'] / to_rate_data['rate']
            converted_amount = usd_amount / to_rate_data['rate']
        
        return jsonify({
            'success': True,
            'data': {
                'original_amount': amount,
                'original_currency': from_currency,
                'converted_amount': converted_amount,
                'target_currency': to_currency,
                'exchange_rate': exchange_rate,
                'timestamp': datetime.now().isoformat()
            }
        })
        
    except Exception as e:
        logging.error(f"币种转换失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'币种转换失败: {str(e)}'
        }), 500

@app.route('/api/transfer-funds-summary', methods=['POST'])
def transfer_funds_summary_api():
    """获取转入转出资金汇总接口"""
    try:
        logger.info("🔄 收到转入转出资金汇总请求")
        
        # 获取请求参数
        data = request.get_json() or {}
        st_timestamp = data.get('st_timestamp', 0)
        et_timestamp = data.get('et_timestamp', 0)
        
        logger.info(f"📊 请求参数: st_timestamp={st_timestamp}, et_timestamp={et_timestamp}")
        
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({
                'success': False,
                'message': '获取token失败'
            }), 500
        
        # 调用转入转出汇总函数
        result = get_transfer_funds_summary(user_info, st_timestamp, et_timestamp)
        
        if result['success']:
            # 优化响应结构，突出显示转入转出总额
            summary_data = result['data']
            
            # 构建优化后的响应
            optimized_response = {
                'success': True,
                'data': {
                    # 顶层显示关键统计数据
                    'summary': {
                        'total_transfer_in_usd': summary_data['total_transfer_in_usd'],
                        'total_transfer_out_usd': summary_data['total_transfer_out_usd'],
                        'net_transfer_usd': summary_data['net_transfer_usd'],
                        'total_in_count': summary_data['summary']['total_in_count'],
                        'total_out_count': summary_data['summary']['total_out_count'],
                        'currencies_used': summary_data['summary']['currencies_used']
                    },
                    # 按币种统计
                    'by_currency': {
                        'original': summary_data['currency_stats'],
                        'in_usd': summary_data['currency_stats_usd']
                    },
                    # 详细记录
                    'details': summary_data['transfer_details']
                },
                'message': '转入转出资金汇总获取成功'
            }
            
            return jsonify(optimized_response)
        else:
            return jsonify(result), 500
            
    except Exception as e:
        logger.error(f"❌ 转入转出资金汇总接口异常: {e}")
        return jsonify({
            'success': False,
            'message': f'服务器错误: {str(e)}'
        }), 500

@app.route('/api/bill-details', methods=['POST'])
def bill_details_api():
    """获取账单明细接口"""
    try:
        logger.info("🔄 收到账单明细请求")
        
        # 获取请求参数
        data = request.get_json() or {}
        page = data.get('page', 1)
        page_size = data.get('page_size', 10)
        cause = data.get('cause', '')
        st_timestamp = data.get('st_timestamp', 0)
        et_timestamp = data.get('et_timestamp', 0)
        
        logger.info(f"📊 请求参数: page={page}, page_size={page_size}, cause='{cause}', st_timestamp={st_timestamp}, et_timestamp={et_timestamp}")
        
        # 使用token管理器获取或刷新token
        user_info = get_or_refresh_token()
        if not user_info:
            return jsonify({
                'success': False,
                'message': '获取token失败',
                'data': []
            }), 500
        
        # 调用账单明细函数
        result = get_bill_details(
            user_info, 
            page=page,
            page_size=page_size,
            cause=cause,
            st_timestamp=st_timestamp,
            et_timestamp=et_timestamp
        )
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 500
            
    except Exception as e:
        logger.error(f"❌ 账单明细接口异常: {e}")
        return jsonify({
            'success': False,
            'message': f'服务器错误: {str(e)}',
            'data': []
        }), 500

def get_transfer_funds_summary(user_info, st_timestamp=0, et_timestamp=0):
    """获取转入转出资金汇总 - 支持多币种转换，amount取绝对值"""
    try:
        logger.info("🔄 开始获取转入转出资金汇总...")
        
        # 构建请求头 - 使用与curl一致的格式
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': user_info.get('authorization', ''),
            'byplatform': 'android',
            'device-id': str(user_info.get('device_id', '')),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': 'dev.gapi-futures-contract.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh_token', ''),
            'sign': '84B8E9625F4ACB0947F5A399E7F5B237', # 使用curl中的sign值
            'timestamp': str(int(time.time() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        # 初始化数据收集变量
        all_bills_data = []
        current_page = 1
        has_more_data = True
        url = "http://192.168.110.81:9080/api/v1/futures-contract/asset/bill-list?lang=zh-cn&language=zh-cn"
        
        # 分页循环获取所有数据
        while has_more_data:
            # 构建请求数据
            data = {
                "st_timestamp": st_timestamp,
                "page": current_page,
                "cause": "",  # 空字符串，获取所有类型
                "currency": None,  # None，获取所有币种
                "et_timestamp": et_timestamp,
                "page_size": 10  # 每页10条
            }
            
            logger.info(f"📡 请求转入转出资金数据 (第{current_page}页): {url}")
            logger.info(f"📊 请求参数: {data}")
            
            # 发送请求
            response = requests.post(url, headers=headers, json=data, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('code') == 200:
                    page_data = result.get('data', [])
                    logger.info(f"✅ 获取到第{current_page}页数据: {len(page_data)}条")
                    
                    # 如果当前页没有数据，则结束循环
                    if not page_data:
                        has_more_data = False
                        logger.info(f"🏁 没有更多数据，结束翻页")
                    else:
                        # 添加到总数据集
                        all_bills_data.extend(page_data)
                        # 继续下一页
                        current_page += 1
                else:
                    error_msg = result.get('msg', '接口返回错误')
                    logger.error(f"❌ 账单接口返回错误: {error_msg}")
                    has_more_data = False
            else:
                logger.error(f"❌ 账单接口请求失败: {response.status_code}")
                has_more_data = False
        
        logger.info(f"📊 总共获取到 {len(all_bills_data)} 条账单数据")
        
        # 添加调试：查看所有TRANS类型的记录
        trans_records = [bill for bill in all_bills_data if bill.get('cause') == 'TRANS']
        logger.info(f"🔍 找到 {len(trans_records)} 条TRANS记录:")
        for i, record in enumerate(trans_records):
            logger.info(f"  记录{i+1}: {record.get('in_out')} - {record.get('amount')} {record.get('currency')} - {record.get('created_time')}")
        
        # 计算转入转出汇总
        summary = calculate_transfer_summary(all_bills_data)
        logger.info(f"🎯 转入转出汇总计算完成: {summary}")
        
        return {
            "success": True,
            "data": summary,
            "message": "转入转出资金汇总获取成功"
        }
            
    except Exception as e:
        logger.error(f"❌ 获取转入转出资金汇总失败: {e}")
        return {
            "success": False,
            "message": f"获取转入转出资金汇总失败: {str(e)}",
            "data": {}
        }

def get_bill_details(user_info, page=1, page_size=10, cause='', st_timestamp=0, et_timestamp=0):
    """获取账单明细数据 - 专门用于账单明细功能"""
    try:
        logger.info("🔄 开始获取账单明细数据...")
        
        # 构建请求头 - 使用与原有账单功能一致的格式
        headers = {
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': '*/*',
            'AppVersionName': '2.8.700',
            'Authorization': user_info.get('authorization', ''),
            'byplatform': 'android',
            'device-id': str(user_info.get('device_id', '')),
            'device-uuid': user_info.get('device_uuid', ''),
            'host': 'dev.gapi-futures-contract.biya.in',
            'Machine': 'samsung-SM-S9010,14,o',
            'refresh-token': user_info.get('refresh_token', ''),
            'sign': 'E4F0F2F356C2471559EE09033BC1AE20',  # 使用原有账单功能的sign值
            'timestamp': str(int(time.time() * 1000)),
            'User-Agent': 'android(14)'
        }
        
        # 获取用户账号信息
        account_id = user_info.get('account_id', '')
        user_id = user_info.get('user_id', '')
        
        # 初始化数据收集变量
        all_bills_data = []
        current_page = page
        has_more_data = True
        url = "http://192.168.110.81:9080/api/v1/futures-contract/asset/bill-list?lang=zh-cn&language=zh-cn"
        
        # 构建请求数据 - 使用与原有账单功能一致的格式
        data = {
            "st_timestamp": st_timestamp,
            "page": current_page,
            "cause": cause,
            "currency": None,  # Python的None，正确的语法
            "et_timestamp": et_timestamp,
            "page_size": page_size,
            "name": account_id or user_id  # 添加name参数
        }
        
        logger.info(f"📡 请求账单明细数据: {url}")
        logger.info(f"📊 请求参数: {data}")
        
        # 发送请求
        response = requests.post(url, headers=headers, json=data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('code') == 200:
                bills_data = result.get('data', [])
                logger.info(f"✅ 获取到 {len(bills_data)} 条账单数据")
                
                # 格式化账单数据
                formatted_bills = []
                for bill in bills_data:
                    # 解析订单类型（从oid字段提取）
                    oid = bill.get('oid', '')
                    order_type = 'UNKNOWN'
                    if 'MKT' in oid:
                        order_type = 'MKT'
                    elif 'LMT' in oid:
                        order_type = 'LMT'
                    elif 'STP' in oid:
                        order_type = 'STP'
                        
                    # 获取原始金额和货币
                    original_amount = bill.get('amount', '0')
                    original_currency = bill.get('currency', '').upper()
                    
                    # 构建格式化的账单记录
                    formatted_bill = {
                        'id': bill.get('id', ''),
                        'time': bill.get('created_time', ''),
                        'cause': bill.get('cause', ''),
                        'cause_desc': bill.get('cause_desc', ''),
                        'amount': original_amount,
                        'currency': original_currency,
                        'in_out': bill.get('in_out', ''),
                        'symbol': bill.get('symbol', ''),
                        'oid': oid,
                        'order_type': order_type,
                        'from': bill.get('from', ''),
                        'to': bill.get('to', '')
                    }
                    
                    formatted_bills.append(formatted_bill)
                
                # 构建分页信息
                pagination_info = {
                    'current_page': current_page,
                    'page_size': page_size,
                    'total_records': len(formatted_bills),
                    'has_more': len(formatted_bills) >= page_size
                }
                
                return {
                    'success': True,
                    'data': formatted_bills,
                    'pagination': pagination_info,
                    'message': '账单明细获取成功'
                }
            else:
                error_msg = result.get('msg', '接口返回错误')
                logger.error(f"❌ 账单接口返回错误: {error_msg}")
                return {
                    'success': False,
                    'message': error_msg,
                    'data': []
                }
        else:
            logger.error(f"❌ 账单接口请求失败: {response.status_code}")
            return {
                'success': False,
                'message': f'请求失败，状态码: {response.status_code}',
                'data': []
            }
            
    except Exception as e:
        logger.error(f"❌ 获取账单明细失败: {e}")
        return {
            'success': False,
            'message': f'获取账单明细失败: {str(e)}',
            'data': []
        }
def calculate_transfer_summary(bills_data):
    """计算转入转出资金汇总 - 支持多币种转换，amount取绝对值"""
    try:
        logger.info("📊 开始计算转入转出资金汇总...")
        logger.info(f"📊 输入数据总数: {len(bills_data)}")
        
        # 检查数据完整性
        trans_records = [bill for bill in bills_data if bill.get('cause') == 'TRANS']
        logger.info(f"🔍 TRANS记录总数: {len(trans_records)}")
        
        in_records = [bill for bill in trans_records if bill.get('in_out') == 'IN']
        out_records = [bill for bill in trans_records if bill.get('in_out') == 'OUT']
        logger.info(f"📊 转入记录数: {len(in_records)}, 转出记录数: {len(out_records)}")
        
        # 初始化统计变量
        total_transfer_in_usd = 0.0   # 总转入USD
        total_transfer_out_usd = 0.0  # 总转出USD
        transfer_details = []         # 转入转出明细
        
        # 按币种分类统计
        currency_stats = {
            'in': {},    # 转入按币种统计 {'USD': 总额, 'EUR': 总额, ...}
            'out': {}    # 转出按币种统计 {'USD': 总额, 'EUR': 总额, ...}
        }
        
        # 遍历所有账单数据
        for bill in bills_data:
            # 只处理划转类型的数据
            if bill.get('cause') == 'TRANS':
                currency = bill.get('currency', 'USD')
                amount_str = bill.get('amount', '0')
                in_out = bill.get('in_out', '')
                created_time = bill.get('created_time', '')
                
                # 修正：直接取绝对值
                try:
                    amount = abs(float(amount_str))
                except ValueError:
                    logger.warning(f"⚠️ 金额解析失败: {amount_str}")
                    continue
                
                # 按币种累加原始金额（未转换前）
                if in_out == 'IN':
                    if currency not in currency_stats['in']:
                        currency_stats['in'][currency] = 0
                    currency_stats['in'][currency] += amount
                elif in_out == 'OUT':
                    if currency not in currency_stats['out']:
                        currency_stats['out'][currency] = 0
                    currency_stats['out'][currency] += amount
                
                # 判断转入还是转出
                if in_out == 'IN':
                    transfer_type = '转入'
                    # 转换为USD
                    amount_usd = convert_currency_to_usd_sync(amount, currency)
                    total_transfer_in_usd += amount_usd
                    
                    transfer_details.append({
                        'type': '转入',
                        'currency': currency,
                        'amount': amount,  # 存储绝对值
                        'amount_usd': amount_usd,
                        'time': created_time,
                        'from': bill.get('from', ''),
                        'to': bill.get('to', ''),
                        'original_amount': amount_str  # 保留原始带符号的金额
                    })
                    
                    logger.info(f"💰 转入: {amount} {currency} → {amount_usd:.8f} USD (原始: {amount_str})")
                    
                elif in_out == 'OUT':
                    transfer_type = '转出'
                    # 转换为USD
                    amount_usd = convert_currency_to_usd_sync(amount, currency)
                    total_transfer_out_usd += amount_usd
                    
                    transfer_details.append({
                        'type': '转出',
                        'currency': currency,
                        'amount': amount,  # 存储绝对值
                        'amount_usd': amount_usd,
                        'time': created_time,
                        'from': bill.get('from', ''),
                        'to': bill.get('to', ''),
                        'original_amount': amount_str  # 保留原始带符号的金额
                    })
                    
                    logger.info(f"💸 转出: {amount} {currency} → {amount_usd:.8f} USD (原始: {amount_str})")
        
        # 计算净转入（转入 - 转出）
        net_transfer_usd = total_transfer_in_usd - total_transfer_out_usd
        
        # 按币种统计转换后的USD金额
        currency_stats_usd = {
            'in': {},    # 转入按币种统计（USD）
            'out': {}    # 转出按币种统计（USD）
        }
        
        # 计算每种币种转换为USD后的金额
        for direction in ['in', 'out']:
            for currency, amount in currency_stats[direction].items():
                amount_usd = convert_currency_to_usd_sync(amount, currency)
                currency_stats_usd[direction][currency] = round(amount_usd, 8)
        
        # 构建详细的统计结果
        summary = {
            'total_transfer_in_usd': round(total_transfer_in_usd, 8),      # 总转入USD
            'total_transfer_out_usd': round(total_transfer_out_usd, 8),    # 总转出USD
            'net_transfer_usd': round(net_transfer_usd, 8),               # 净转入USD
            'transfer_details': transfer_details,                         # 明细记录
            'currency_stats': {                                           # 按币种统计原始金额
                'in': currency_stats['in'],
                'out': currency_stats['out']
            },
            'currency_stats_usd': {                                       # 按币种统计USD金额
                'in': currency_stats_usd['in'],
                'out': currency_stats_usd['out']
            },
            'summary': {
                'total_in_count': len([d for d in transfer_details if d['type'] == '转入']),
                'total_out_count': len([d for d in transfer_details if d['type'] == '转出']),
                'currencies_used': list(set([d['currency'] for d in transfer_details]))
            }
        }
        
        # 打印详细的统计日志
        logger.info(f"🎯 转入转出汇总计算完成:")
        logger.info(f"   总转入: {total_transfer_in_usd:.8f} USD")
        logger.info(f"   总转出: {total_transfer_out_usd:.8f} USD")
        logger.info(f"   净转入: {net_transfer_usd:.8f} USD")
        logger.info(f"   转入笔数: {summary['summary']['total_in_count']}")
        logger.info(f"   转出笔数: {summary['summary']['total_out_count']}")
        
        # 打印按币种统计的详细信息
        logger.info(f"📊 按币种统计转入金额:")
        for currency, amount in currency_stats['in'].items():
            usd_amount = currency_stats_usd['in'].get(currency, 0)
            logger.info(f"   {currency}: {amount:.8f} → {usd_amount:.8f} USD")
            
        logger.info(f"📊 按币种统计转出金额:")
        for currency, amount in currency_stats['out'].items():
            usd_amount = currency_stats_usd['out'].get(currency, 0)
            logger.info(f"   {currency}: {amount:.8f} → {usd_amount:.8f} USD")
        
        return summary
        
    except Exception as e:
        logger.error(f"❌ 计算转入转出汇总失败: {e}")
        return {
            'total_transfer_in_usd': 0,
            'total_transfer_out_usd': 0,
            'net_transfer_usd': 0,
            'transfer_details': [],
            'summary': {}
        }

def convert_currency_to_usd_sync(amount, from_currency):
    """同步币种转换 - 复用现有的汇率转换逻辑"""
    try:
        if from_currency == 'USD':
            return amount
        
        logger.info(f" 开始币种转换: {amount} {from_currency} → USD")
        
        # 方法1：调用现有的汇率转换API
        try:
            url = f"http://localhost:5001/api/exchange-rate/{from_currency}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success') and result.get('data'):
                    rate = float(result['data']['rate'])
                    usd_amount = amount * rate
                    logger.info(f"✅ 汇率API转换成功: {amount} {from_currency} × {rate} = {usd_amount:.8f} USD")
                    return usd_amount
                else:
                    raise Exception(f"汇率API返回异常: {result}")
            else:
                raise Exception(f"汇率API调用失败: {response.status_code}")
                
        except Exception as api_error:
            logger.warning(f"⚠️ 汇率API调用失败，使用备用汇率: {api_error}")
        
        # 方法2：使用备用汇率（当API调用失败时）
        backup_rates = {
            'EUR': 1.1658,
            'HKD': 0.1274,
            'JPY': 0.0067,
            'CNH': 0.1381,
            'SGD': 0.7419,
            'GBP': 1.2856,
            'AUD': 0.6589,
            'CAD': 0.7321
        }
        
        backup_rate = backup_rates.get(from_currency.upper(), 1.0)
        usd_amount = amount * backup_rate
        logger.info(f" 使用备用汇率: {amount} {from_currency} × {backup_rate} = {usd_amount:.8f} USD")
        return usd_amount
        
    except Exception as e:
        logger.error(f"❌ 币种转换失败 {from_currency} → USD: {e}")
        return amount  # 转换失败时返回原始金额

# 启动Flask应用
if __name__ == '__main__':
    logger.info("🚀 启动期货交易计算器后端服务...")
    logger.info("📍 服务地址: http://localhost:5001")
    logger.info("📋 可用接口:")
    logger.info("   - GET /api/health - 健康检查")
    logger.info("   - GET /api/positions - 获取持仓数据")
    logger.info("   - GET /api/orders - 获取订单数据")
    logger.info("   - GET /api/contract/<symbol> - 获取合约信息")
    logger.info("   - GET /api/contract-margin/<symbol> - 获取合约保证金信息（含优惠时段判断）")
    logger.info("   - GET /api/calculate-realized-profit-loss - 计算已实现盈亏")
    logger.info("   - POST /api/refresh-token - 刷新token")
    logger.info("   - POST /api/position-realized-profit-loss - 获取持仓详细盈亏数据")
    logger.info("   - POST /api/bill-list - 获取账单列表数据（支持分页和对账统计）")
    logger.info("   - POST /api/history-positions - 获取历史仓位数据（新增功能，不影响现有接口）")
    logger.info("   - POST /api/history-profit-loss-detail - 获取历史持仓盈亏明细")
    logger.info("   - GET /api/exchange-rate/<currency> - 获取指定币种对USD的实时汇率")
    logger.info("   - GET /api/exchange-rates - 获取所有支持的汇率")
    logger.info("   - POST /api/convert-currency - 币种转换API")
    logger.info("   - POST /api/bill-details - 获取账单明细数据（新增功能）")
    logger.info("   - POST /api/transfer-funds-summary - 获取转入转出资金汇总")
    app.run(host='0.0.0.0', port=5001, debug=True)