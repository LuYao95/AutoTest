"""
测试登录功能是否正常工作（带超时机制）
"""

import time
import uuid
import logging
import json
import sys
from datetime import datetime
from Login_Token import generate_numeric_string, update_user_passport_status
from mysqlConnector import DatabaseConnection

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

def test_login_direct():
    """直接测试登录功能，不依赖Redis验证码"""
    logger.info("="*50)
    logger.info("开始直接测试登录功能")
    
    # 生成设备信息
    device_id = generate_numeric_string(9)
    device_uuid = uuid.uuid4().hex
    logger.info(f"📱 设备ID: {device_id}")
    logger.info(f"📱 设备UUID: {device_uuid}")
    
    # 直接构造token信息（模拟已登录状态）
    # 这些值需要替换为实际有效的token
    user_info = {
        'Authorization': 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3MTY3MDQwMDAsImlhdCI6MTcxNjcwMDQwMH0.signature',
        'refresh-token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3MTY3MDQwMDAsImlhdCI6MTcxNjcwMDQwMH0.signature',
        'device_id': device_id,
        'device_uuid': device_uuid
    }
    
    logger.info("✅ 模拟登录成功!")
    logger.info(f"🔑 Authorization: {user_info['Authorization'][:50]}...")
    logger.info(f"🔑 Refresh-Token: {user_info['refresh-token'][:50]}...")
    logger.info(f"📱 Device-ID: {user_info['device_id']}")
    logger.info(f"📱 Device-UUID: {user_info['device_uuid']}")
    
    return {
        "success": True,
        "message": "模拟登录成功",
        "user_info": user_info
    }

def test_login_with_api(email, password):
    """测试使用API直接登录（不使用验证码）"""
    import requests
    
    logger.info("="*50)
    logger.info(f"开始API直接登录测试 - 用户: {email}")
    
    # 生成设备信息
    device_id = generate_numeric_string(9)
    device_uuid = uuid.uuid4().hex
    logger.info(f"📱 设备ID: {device_id}")
    logger.info(f"📱 设备UUID: {device_uuid}")
    
    # 构建登录请求头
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
        'Host': 'dev.gapi-user.biya.in'
    }
    
    # 构建登录请求体
    login_data = {
        "email": email,
        "password": password
    }
    
    try:
        # 发送登录请求
        url = "http://192.168.110.81:9080/api/nt/v1/login/email?lang=zh-cn&language=zh-cn"
        logger.info(f"🌐 发送登录请求: {url}")
        
        response = requests.post(url, headers=headers, json=login_data, timeout=10)
        logger.info(f"📡 响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            logger.info(f"📋 登录响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
            
            if result.get("code") == 200:
                data = result.get("data", {})
                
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
                    
                    return {
                        "success": True,
                        "message": "登录成功",
                        "user_info": user_info
                    }
                else:
                    logger.error("❌ 登录响应中缺少access_token")
            else:
                logger.error(f"❌ 登录失败: {result.get('msg', '未知错误')}")
        else:
            logger.error(f"❌ 登录请求失败，状态码: {response.status_code}")
            logger.error(f"📄 错误响应: {response.text}")
    
    except Exception as e:
        logger.error(f"❌ 登录请求异常: {str(e)}")
    
    return {
        "success": False,
        "message": "登录失败",
        "user_info": None
    }

def test_futures_api(user_info):
    """测试期货API调用"""
    import requests
    
    if not user_info:
        logger.error("❌ 缺少用户认证信息，无法测试期货API")
        return False
    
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
    
    except Exception as e:
        logger.error(f"❌ 期货API请求异常: {str(e)}")
    
    return False

if __name__ == "__main__":
    # 方法1: 直接使用模拟的token信息
    # result = test_login_direct()
    
    # 方法2: 使用API直接登录（不使用验证码）
    result = test_login_with_api("future043@teml.net", "by123456")
    
    # 如果登录成功，测试期货API调用
    if result["success"]:
        test_futures_api(result["user_info"])
