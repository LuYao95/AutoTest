"""
测试原始登录功能，尽量保持原始代码不变
"""

import time
import uuid
import logging
import sys
from datetime import datetime
from Login_Token import generate_numeric_string, update_user_passport_status
from mysqlConnector import DatabaseConnection
from LoginUtil import LoginUser

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("original_login_test.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def test_original_login():
    """测试原始登录功能"""
    logger.info("="*50)
    logger.info("开始测试原始登录功能")
    
    # 数据库配置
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
        logger.info(f"✅ 用户护照状态已更新为未通过")
        
        # 创建登录用户实例 - 使用原始代码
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
        
        # 获取用户token - 使用原始代码
        logger.info(f"🔐 正在登录用户: {email}")
        start_time = time.time()
        
        try:
            # 调用原始的get_token函数
            user_info = token.get_token(email, password)
            end_time = time.time()
            
            logger.info(f"✅ 登录成功! 耗时: {end_time - start_time:.2f} 秒")
            logger.info(f"🔑 Authorization: {user_info['Authorization'][:50]}...")
            logger.info(f"🔑 Refresh-Token: {user_info['refresh-token'][:50]}...")
            logger.info(f"📱 Device-ID: {user_info['device_id']}")
            logger.info(f"📱 Device-UUID: {user_info['device_uuid']}")
            
            # 更新用户护照状态为通过
            update_user_passport_status(db, email, True)
            logger.info(f"✅ 用户护照状态已更新为通过")
            
            return user_info
            
        except Exception as e:
            end_time = time.time()
            logger.error(f"❌ 登录失败: {e}")
            logger.error(f"❌ 耗时: {end_time - start_time:.2f} 秒")
            return None
        
    except Exception as e:
        logger.error(f"❌ 测试过程中发生错误: {e}")
        return None
    finally:
        # 关闭数据库连接
        db.close()
        logger.info("🔌 数据库连接已关闭")
        logger.info("="*50)

if __name__ == "__main__":
    user_info = test_original_login()
    
    if user_info:
        logger.info("登录测试成功!")
    else:
        logger.error("登录测试失败!")
