"""
测试登录功能是否正常工作（使用正确的登录流程）
"""

import time
import uuid
import logging
import json
import sys
from datetime import datetime
from Login_Token import generate_numeric_string
from redisUtil import RedisHelper
from optiontest import encryption_parameter_for_go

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

def test_login_with_code(email, password, timeout=60):
    """测试使用验证码登录（与原始流程一致）"""
    import requests
    
    logger.info("="*50)
    logger.info(f"开始正确的登录流程测试 - 用户: {email}")
    
    # 生成设备信息
    device_id = generate_numeric_string(9)
    device_uuid = uuid.uuid4().hex
    logger.info(f"📱 设备ID: {device_id}")
    logger.info(f"📱 设备UUID: {device_uuid}")
    
    # 构建请求头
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
    
    try:
        # 步骤1: 请求验证码
        logger.info("步骤1: 请求验证码")
        json_data = {"email": email}
        encrypted_parameters = encryption_parameter_for_go(json_data)
        
        code_url = "http://192.168.110.81:9080/api/nt/v1/login/code?lang=zh-cn&language=zh-cn"
        logger.info(f"🌐 发送验证码请求: {code_url}")
        
        code_response = requests.post(code_url, headers=headers, json=encrypted_parameters, timeout=10)
        logger.info(f"📡 验证码请求响应状态码: {code_response.status_code}")
        
        if code_response.status_code != 200:
            logger.error(f"❌ 验证码请求失败，状态码: {code_response.status_code}")
            logger.error(f"📄 错误响应: {code_response.text}")
            return {"success": False, "message": "验证码请求失败", "user_info": None}
        
        code_result = code_response.json()
        logger.info(f"📋 验证码请求响应: {json.dumps(code_result, indent=2, ensure_ascii=False)}")
        
        if code_result.get("code") != 200:
            logger.error(f"❌ 验证码请求返回错误: {code_result.get('msg', '未知错误')}")
            return {"success": False, "message": f"验证码请求返回错误: {code_result.get('msg')}", "user_info": None}
        
        # 步骤2: 从Redis获取验证码
        logger.info("步骤2: 从Redis获取验证码")
        redis_key = f"{email}_wallet_login"
        logger.info(f"Redis键名: {redis_key}")
        
        # 初始化Redis工具
        redis_tool = RedisHelper()
        redis_tool.switch_db(15)  # 切换到数据库15
        
        # 设置超时时间
        start_time = time.time()
        verification_code = None
        
        # 循环等待验证码，直到超时
        while time.time() - start_time < timeout:
            verification_code = redis_tool.get_key(redis_key)
            if verification_code:
                logger.info(f"✅ 获取到验证码: {verification_code}")
                break
            
            logger.info("等待验证码...")
            time.sleep(2)  # 每2秒检查一次
        
        if not verification_code:
            logger.error(f"❌ 等待验证码超时 ({timeout}秒)")
            return {"success": False, "message": "等待验证码超时", "user_info": None}
        
        # 步骤3: 使用验证码登录
        logger.info("步骤3: 使用验证码登录")
        login_data = {
            "password": password,
            "email": email,
            "code": verification_code
        }
        encrypted_login_parameters = encryption_parameter_for_go(login_data)
        
        login_url = "http://192.168.110.81:9080/api/nt/v1/login/emailV2?lang=zh-cn&language=zh-cn"
        logger.info(f"🌐 发送登录请求: {login_url}")
        
        login_response = requests.post(login_url, headers=headers, json=encrypted_login_parameters, timeout=10)
        logger.info(f"📡 登录响应状态码: {login_response.status_code}")
        
        if login_response.status_code != 200:
            logger.error(f"❌ 登录请求失败，状态码: {login_response.status_code}")
            logger.error(f"📄 错误响应: {login_response.text}")
            return {"success": False, "message": "登录请求失败", "user_info": None}
        
        login_result = login_response.json()
        logger.info(f"📋 登录响应: {json.dumps(login_result, indent=2, ensure_ascii=False)}")
        
        if login_result.get("code") != 200:
            logger.error(f"❌ 登录失败: {login_result.get('msg', '未知错误')}")
            return {"success": False, "message": f"登录失败: {login_result.get('msg')}", "user_info": None}
        
        # 提取token信息
        data = login_result.get("data", {})
        access_token = data.get("access_token", "")
        refresh_token = data.get("refresh_token", "")
        
        if not access_token:
            logger.error("❌ 登录响应中缺少access_token")
            return {"success": False, "message": "登录响应中缺少access_token", "user_info": None}
        
        # 构建用户信息
        user_info = {
            'Authorization': f"Bearer {access_token}",
            'refresh-token': refresh_token,
            'device_id': str(data.get("device_id", device_id)),
            'device_uuid': device_uuid
        }
        
        logger.info("✅ 登录成功!")
        logger.info(f"🔑 Authorization: {user_info['Authorization'][:50]}...")
        logger.info(f"🔑 Refresh-Token: {user_info['refresh-token'][:50]}...")
        logger.info(f"📱 Device-ID: {user_info['device_id']}")
        logger.info(f"📱 Device-UUID: {user_info['device_uuid']}")
        
        return {
            "success": True,
            "message": "登录成功",
            "user_info": user_info
        }
        
    except Exception as e:
        logger.error(f"❌ 登录过程异常: {str(e)}")
        return {"success": False, "message": f"登录过程异常: {str(e)}", "user_info": None}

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
            logger.error(f"📄 错误响应: {response.text}")
    
    except Exception as e:
        logger.error(f"❌ 期货API请求异常: {str(e)}")
    
    return False

if __name__ == "__main__":
    # 使用正确的登录流程测试
    result = test_login_with_code("future043@teml.net", "by123456", timeout=30)
    
    # 如果登录成功，测试期货API调用
    if result["success"]:
        test_futures_api(result["user_info"])
