# -*- coding: utf-8 -*-
import time
import uuid
import random
import string
import requests
import json
from LoginUtil import LoginUser
from mysqlConnector import DatabaseConnection
from redisUtil import RedisHelper
from register import CreateUser

def generate_numeric_string(length=9):
    """生成指定长度的数字字符串"""
    return ''.join(random.choice(string.digits) for _ in range(length))

def update_user_passport_status(db, email, is_passport):
    """更新用户护照状态"""
    try:
        select_query = f"SELECT * FROM biya_user WHERE email = '{email.lower()}'"
        results = db.fetch_data(select_query)
        if results:
            user_id = results[0][0]
            update_query = f"UPDATE biya_user_config SET is_passport = {1 if is_passport else 0} WHERE user_id = {user_id}"
            db.execute_query(update_query)
            print(f"✅ 用户 {email} 护照状态已更新为: {is_passport}")
        else:
            print(f"⚠️ 未找到用户: {email}")
    except Exception as e:
        print(f"❌ 更新用户护照状态失败: {e}")

def call_futures_position_api(user_info):
    """调用期货持仓列表接口"""
    print("\n" + "="*50)
    print("📊 开始调用期货持仓列表接口...")
    
    # 使用登录获取的token信息构建请求头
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
    
    print(f"🌐 请求URL: {url}")
    print(f"📱 Device-ID: {user_info['device_id']}")
    print(f"📱 Device-UUID: {user_info['device_uuid']}")
    
    try:
        response = requests.post(url, headers=headers, json=data)
        print(f"📡 响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            try:
                result = response.json()
                print("\n📋 期货持仓列表响应:")
                print(json.dumps(result, indent=2, ensure_ascii=False))
                
                if result.get('code') == 200:
                    print("✅ 期货持仓列表获取成功！")
                    positions = result.get('data', [])  # 直接获取data数组
                    print(f"📊 持仓数量: {len(positions)}")
                    
                    # 显示持仓详情
                    if positions:
                        print("\n📈 持仓详情:")
                        for i, position in enumerate(positions, 1):
                            print(f"\n  持仓 {i}:")
                            print(f"    🏷️  合约: {position.get('symbol', 'N/A')}")
                            print(f"    📈 方向: {position.get('p_side', 'N/A')}")
                            print(f"    📊 数量: {position.get('qty', 'N/A')}")
                            print(f"    💰 开仓价: {position.get('open_price', 'N/A')}")
                            print(f"    📈 当前价: {position.get('last_price', 'N/A')}")
                            print(f"    💸 盈亏: {position.get('income', 'N/A')}")
                            print(f"    📊 盈亏率: {position.get('income_rate', 'N/A')}%")
                            print(f"    💰 平均开仓价: {position.get('open_avg_price_all', 'N/A')}")
                    else:
                        print("📭 当前没有持仓")
                else:
                    print(f"❌ 持仓接口返回错误: {result.get('msg', '未知错误')}")
                    print(f"❌ 错误代码: {result.get('code', 'N/A')}")
                    
            except json.JSONDecodeError:
                print("❌ 响应不是有效的JSON格式")
                print(f"📄 原始响应: {response.text}")
        else:
            print(f"❌ 持仓接口请求失败，状态码: {response.status_code}")
            print(f"📄 错误响应: {response.text}")
            
    except Exception as e:
        print(f"❌ 持仓接口请求异常: {e}")

def get_positions_data():
    """获取持仓数据，供Flask接口调用"""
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
        print("✅ 数据库连接成功")
        
        # 用户信息
        email = "future043@teml.net"
        password = "by123456"
        
        # 生成设备信息
        device_id = generate_numeric_string(9)
        device_uuid = uuid.uuid4().hex
        print(f"📱 设备ID: {device_id}")
        print(f"📱 设备UUID: {device_uuid}")
        
        # 更新用户护照状态为未通过
        update_user_passport_status(db, email, False)
        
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
        print(f"🔐 正在登录用户: {email}")
        user_info = token.get_token(email, password)
        
        # 更新用户护照状态为通过
        update_user_passport_status(db, email, True)
        
        # 调用期货持仓列表接口
        positions_data = call_futures_position_api_for_data(user_info)
        
        return {
            "success": True,
            "message": "持仓数据获取成功",
            "data": positions_data,
            "user_info": {
                "device_id": user_info['device_id'],
                "device_uuid": user_info['device_uuid'],
                "authorization": user_info['Authorization'],
                "refresh_token": user_info['refresh-token']
            }
        }
        
    except Exception as e:
        print(f"❌ 程序执行异常: {e}")
        return {
            "success": False,
            "message": f"获取持仓数据失败: {str(e)}",
            "data": [],
            "user_info": {}
        }
    finally:
        # 关闭数据库连接
        db.close()
        print("🔌 数据库连接已关闭")

def call_futures_position_api_for_data(user_info):
    """调用期货持仓列表接口并返回数据"""
    print("\n" + "="*50)
    print("📊 开始调用期货持仓列表接口...")
    
    # 使用登录获取的token信息构建请求头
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
    
    print(f"🌐 请求URL: {url}")
    print(f"📱 Device-ID: {user_info['device_id']}")
    print(f"📱 Device-UUID: {user_info['device_uuid']}")
    
    try:
        response = requests.post(url, headers=headers, json=data)
        print(f"📡 响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            try:
                result = response.json()
                print("\n📋 期货持仓列表响应:")
                print(json.dumps(result, indent=2, ensure_ascii=False))
                
                if result.get('code') == 200:
                    print("✅ 期货持仓列表获取成功！")
                    positions = result.get('data', [])
                    print(f"📊 持仓数量: {len(positions)}")
                    
                    # 返回持仓数据
                    return positions
                else:
                    print(f"❌ 持仓接口返回错误: {result.get('msg', '未知错误')}")
                    print(f"❌ 错误代码: {result.get('code', 'N/A')}")
                    return []
                    
            except json.JSONDecodeError:
                print("❌ 响应不是有效的JSON格式")
                print(f"📄 原始响应: {response.text}")
                return []
        else:
            print(f"❌ 持仓接口请求失败，状态码: {response.status_code}")
            print(f"📄 错误响应: {response.text}")
            return []
            
    except Exception as e:
        print(f"❌ 持仓接口请求异常: {e}")
        return []

def main():
    """主函数 - 保持原有功能"""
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
        print("✅ 数据库连接成功")
        
        # 用户信息
        email = "future043@teml.net"
        password = "by123456"
        
        # 生成设备信息
        device_id = generate_numeric_string(9)
        device_uuid = uuid.uuid4().hex
        print(f"📱 设备ID: {device_id}")
        print(f"📱 设备UUID: {device_uuid}")
        
        # 更新用户护照状态为未通过
        update_user_passport_status(db, email, False)
        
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
        print(f"🔐 正在登录用户: {email}")
        user_info = token.get_token(email, password)
        
        # 更新用户护照状态为通过
        update_user_passport_status(db, email, True)
        
        # 输出token信息
        print("🎉 登录成功！Token信息:")
        print(f"Authorization: {user_info['Authorization']}")
        print(f"Refresh-Token: {user_info['refresh-token']}")
        print(f"Device-ID: {user_info['device_id']}")
        print(f"Device-UUID: {user_info['device_uuid']}")
        
        # 格式化输出（保持原有格式）
        formatted_output = f"{user_info['Authorization']},{user_info['refresh-token']},{user_info['device_id']},{user_info['device_uuid']}"
        print(f"\n📋 格式化输出: {formatted_output}")
        
        # 调用期货持仓列表接口
        call_futures_position_api(user_info)
        
    except Exception as e:
        print(f"❌ 程序执行异常: {e}")
    finally:
        # 关闭数据库连接
        db.close()
        print("🔌 数据库连接已关闭")

if __name__ == '__main__':
    main()


