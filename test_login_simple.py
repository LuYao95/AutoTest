"""
简化版登录测试脚本
"""

import time
import uuid
import logging
import json
import sys
import requests
from datetime import datetime
from Login_Token import generate_numeric_string

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("login_test.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def test_login_simple():
    """使用简化方法测试登录"""
    logger.info("="*50)
    logger.info("开始简化版登录测试")
    
    # 从Login_Token.py中提取的登录代码
    try:
        # 生成设备信息
        device_id = generate_numeric_string(9)
        device_uuid = uuid.uuid4().hex
        logger.info(f"📱 设备ID: {device_id}")
        logger.info(f"📱 设备UUID: {device_uuid}")
        
        # 用户信息
        email = "future043@teml.net"
        password = "by123456"
        
        # 创建登录请求头
        headers = {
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
        
        # 直接使用email和password登录（跳过验证码）
        login_url = "http://192.168.110.81:9080/api/nt/v1/login/email?lang=zh-cn&language=zh-cn"
        login_data = {"email": email, "password": password}
        
        logger.info(f"🌐 发送登录请求: {login_url}")
        logger.info(f"📋 登录数据: {json.dumps(login_data, indent=2, ensure_ascii=False)}")
        
        login_response = requests.post(login_url, headers=headers, json=login_data, timeout=30)
        logger.info(f"📡 登录响应状态码: {login_response.status_code}")
        
        if login_response.status_code == 200:
            login_result = login_response.json()
            logger.info(f"📋 登录响应: {json.dumps(login_result, indent=2, ensure_ascii=False)}")
            
            if login_result.get("code") == 200:
                data = login_result.get("data", {})
                
                # 提取token信息
                access_token = data.get("access_token", "")
                refresh_token = data.get("refresh_token", "")
                
                if access_token:
                    user_info = {
                        'Authorization': f"Bearer {access_token}",
                        'refresh-token': refresh_token,
                        'device_id': device_id,
                        'device_uuid': device_uuid
                    }
                    
                    logger.info("✅ 登录成功!")
                    logger.info(f"🔑 Authorization: {user_info['Authorization'][:50]}...")
                    logger.info(f"🔑 Refresh-Token: {user_info['refresh-token'][:50]}...")
                    
                    # 测试期货API
                    test_futures_api(user_info)
                    
                    return True
                else:
                    logger.error("❌ 登录响应中缺少access_token")
            else:
                logger.error(f"❌ 登录失败: {login_result.get('msg', '未知错误')}")
        else:
            logger.error(f"❌ 登录请求失败，状态码: {login_response.status_code}")
            logger.error(f"📄 错误响应: {login_response.text}")
        
        return False
            
    except Exception as e:
        logger.error(f"❌ 登录测试异常: {str(e)}")
        return False

def test_futures_api(user_info):
    """测试期货API调用"""
    logger.info("="*50)
    logger.info("开始测试期货API调用")
    
    # 构建请求头
    headers = {
        'Content-Type': 'application/json; charset=UTF-8',
        'Accept': '*/*',
        'AppVersionName': '2.8.700',
        'Authorization': user_info['Authorization'],
        'byplatform': 'android',
        'device-id': user_info['device_id'],
        'device-uuid': user_info['device_uuid'],
        'host': 'dev.gapi-futures-contract.biya.in',
        'Machine': 'samsung-SM-S9010,14,o',
        'refresh-token': user_info['refresh-token'],
        'sign': 'B260411EC2FF1C7294C297F0142CA319',
        'timestamp': str(int(time.time() * 1000)),
        'User-Agent': 'android(14)'
    }
    
    # 请求数据
    data = {
        "page": 1,
        "category": "current",
        "page_size": 500
    }
    
    # API URL
    url = "http://192.168.110.81:9080/api/v1/futures-contract/asset/get-position-list?lang=zh-cn&language=zh-cn"
    
    logger.info(f"🌐 请求URL: {url}")
    logger.info(f"📱 Device-ID: {user_info['device_id']}")
    logger.info(f"📱 Device-UUID: {user_info['device_uuid']}")
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=10)
        logger.info(f"📡 响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            logger.info(f"📋 期货API响应代码: {result.get('code')}")
            
            if result.get('code') == 200:
                logger.info("✅ 期货API调用成功!")
                positions = result.get('data', [])
                logger.info(f"📊 持仓数量: {len(positions)}")
                return True
            else:
                logger.error(f"❌ 期货API返回错误: {result.get('msg', '未知错误')}")
        else:
            logger.error(f"❌ 期货API请求失败，状态码: {response.status_code}")
            logger.error(f"📄 错误响应: {response.text}")
    
    except Exception as e:
        logger.error(f"❌ 期货API请求异常: {str(e)}")
    
    return False

if __name__ == "__main__":
    test_login_simple()
