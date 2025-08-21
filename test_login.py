"""
测试登录功能是否正常工作
"""

import time
import uuid
import logging
import json
import sys
from datetime import datetime
from Login_Token import generate_numeric_string, update_user_passport_status
from LoginUtil import LoginUser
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

def test_login(email, password):
    """测试用户登录功能"""
    logger.info("="*50)
    logger.info(f"开始测试登录功能 - 用户: {email}")
    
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
        
        # 生成设备信息
        device_id = generate_numeric_string(9)
        device_uuid = uuid.uuid4().hex
        logger.info(f"📱 设备ID: {device_id}")
        logger.info(f"📱 设备UUID: {device_uuid}")
        
        # 更新用户护照状态为未通过
        try:
            update_user_passport_status(db, email, False)
            logger.info(f"✅ 用户护照状态已更新为未通过")
        except Exception as e:
            logger.warning(f"⚠️ 更新用户护照状态失败: {e}")
        
        # 创建登录用户实例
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
        start_time = time.time()
        
        try:
            user_info = token.get_token(email, password)
            end_time = time.time()
            
            logger.info(f"✅ 登录成功! 耗时: {end_time - start_time:.2f} 秒")
            logger.info(f"🔑 Authorization: {user_info['Authorization'][:50]}...")
            logger.info(f"🔑 Refresh-Token: {user_info['refresh-token'][:50]}...")
            logger.info(f"📱 Device-ID: {user_info['device_id']}")
            logger.info(f"📱 Device-UUID: {user_info['device_uuid']}")
            
            # 更新用户护照状态为通过
            try:
                update_user_passport_status(db, email, True)
                logger.info(f"✅ 用户护照状态已更新为通过")
            except Exception as e:
                logger.warning(f"⚠️ 更新用户护照状态失败: {e}")
            
            return {
                "success": True,
                "message": "登录成功",
                "user_info": user_info,
                "login_time": end_time - start_time
            }
            
        except Exception as e:
            end_time = time.time()
            logger.error(f"❌ 登录失败: {e}")
            logger.error(f"❌ 耗时: {end_time - start_time:.2f} 秒")
            
            return {
                "success": False,
                "message": f"登录失败: {str(e)}",
                "user_info": None,
                "login_time": end_time - start_time
            }
        
    except Exception as e:
        logger.error(f"❌ 测试过程中发生错误: {e}")
        return {
            "success": False,
            "message": f"测试过程中发生错误: {str(e)}",
            "user_info": None,
            "login_time": 0
        }
    finally:
        # 关闭数据库连接
        db.close()
        logger.info("🔌 数据库连接已关闭")
        logger.info("="*50)

def batch_test_login(user_list, save_results=True):
    """批量测试多个用户登录"""
    results = []
    success_count = 0
    total_time = 0
    
    logger.info(f"开始批量测试登录 - {len(user_list)} 个用户")
    
    start_total = time.time()
    
    for i, user in enumerate(user_list, 1):
        logger.info(f"测试用户 {i}/{len(user_list)}: {user['email']}")
        result = test_login(user['email'], user['password'])
        results.append({
            "email": user['email'],
            "success": result['success'],
            "message": result['message'],
            "login_time": result['login_time']
        })
        
        if result['success']:
            success_count += 1
            total_time += result['login_time']
        
        # 在用户之间添加短暂延迟，避免请求过于密集
        if i < len(user_list):
            time.sleep(1)
    
    end_total = time.time()
    total_elapsed = end_total - start_total
    
    # 计算统计信息
    success_rate = success_count / len(user_list) * 100 if user_list else 0
    avg_time = total_time / success_count if success_count > 0 else 0
    
    summary = {
        "total_users": len(user_list),
        "success_count": success_count,
        "success_rate": success_rate,
        "average_login_time": avg_time,
        "total_elapsed_time": total_elapsed,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    logger.info("批量登录测试完成")
    logger.info(f"总用户数: {summary['total_users']}")
    logger.info(f"成功登录数: {summary['success_count']}")
    logger.info(f"成功率: {summary['success_rate']:.2f}%")
    logger.info(f"平均登录时间: {summary['average_login_time']:.2f} 秒")
    logger.info(f"总耗时: {summary['total_elapsed_time']:.2f} 秒")
    
    # 保存结果到文件
    if save_results:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        result_file = f"login_test_results_{timestamp}.json"
        
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump({
                "summary": summary,
                "results": results
            }, f, ensure_ascii=False, indent=2)
        
        logger.info(f"测试结果已保存到: {result_file}")
    
    return {
        "summary": summary,
        "results": results
    }

if __name__ == "__main__":
    # 单用户测试
    # test_login("future043@teml.net", "by123456")
    
    # 批量用户测试
    test_users = [
        {"email": "future043@teml.net", "password": "by123456"},
        {"email": "future086@teml.net", "password": "by123456"}
        # 可以添加更多用户
    ]
    
    batch_test_login(test_users)
