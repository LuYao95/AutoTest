import secrets
import string
import time
from datetime import datetime, timezone
from time import sleep

import hashlib
import socket
from httpUtil2 import HttpRequests
from optiontest import encryption_parameter_for_go
from redisUtil import RedisHelper
class LoginUser:
    def __init__(self, base_url=None, headers=None):
        self.base_url = base_url
        self.headers = headers or {}


    def get_token(self,email,pwd):
        # 创建一个新的请求实例，确保不会影响全局headers
        http_requests = HttpRequests(
            base_url=self.base_url,
            headers=self.headers.copy()  # 使用headers的副本而不是引用
        )
        json_data = {"email":email}
        encrypted_parameters = encryption_parameter_for_go(json_data)
        response = http_requests.post('/api/nt/v1/login/code?lang=zh-cn&language=zh-cn', json=encrypted_parameters)
        if response:
            print(response.text)
            value = ""
            while True:
                redis_tool = RedisHelper()
                redis_tool.switch_db(15)  # 切换到 Redis 数据库索引 1
                value = redis_tool.get_key(email+'_wallet_login')
                if value:
                    print("===================获取到验证码======================")
                    print(f"key1 的值是: {value}")
                    break

            json_data = {"password":pwd,"email":email,"code":value}
            encrypted_parameters = encryption_parameter_for_go(json_data)
            
            # 创建新的headers字典，确保它不包含任何认证信息
            clean_headers = self.headers.copy()
            # 确保没有认证信息
            if 'Authorization' in clean_headers:
                clean_headers.pop('Authorization')
            if 'refresh-token' in clean_headers:
                clean_headers.pop('refresh-token')
                
            # 使用干净的headers创建新的请求实例
            login_requests = HttpRequests(
                base_url=self.base_url,
                headers=clean_headers
            )
            
            # 使用新的请求实例发送登录请求
            response = login_requests.post('/api/nt/v1/login/emailV2?lang=zh-cn&language=zh-cn', json=encrypted_parameters)
            if response:
                print(response.text)
                data=response.json()
                
                # 检查登录是否成功
                if data.get("code") != 200:
                    print(f"❌ 登录失败: {data}")
                    raise Exception(f"登录失败: {data.get('msg', '未知错误')}")
                
                # 检查必要字段是否存在
                if not data.get("data", {}).get("access_token"):
                    print(f"❌ 登录响应中缺少access_token: {data}")
                    raise Exception("登录响应中缺少access_token")
                
                # 创建返回的token信息字典，而不是修改全局headers
                token_info = {}
                
                if str(data["data"]["access_token"]).strip():
                    token_info["Authorization"] = "Bearer " + data["data"]["access_token"]
                    
                if str(data["data"].get("refresh_token", "")).strip():
                    token_info["refresh_token"] = data["data"]["refresh_token"]
                else:
                    print("⚠️ 登录响应中没有refresh_token，使用默认值")
                    token_info["refresh_token"] = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3NTUzNDM0OTcsImlhdCI6MTc1Mjc1MTQ5NywianRpIjoiZGUwZWQ4NDUtM2M4YS00Yjk3LWFlMTctZGZlZTgxZTgwODc1In0.ZZvkf_hXfLddKrtttpjiDH0uJa9XO9EgT2IDEWSuVoI"
                
                if str(data["data"].get("device_id", "")).strip():
                    token_info["device_id"] = str(data["data"]["device_id"])
                else:
                    print("⚠️ 登录响应中没有device_id，使用默认值")
                    token_info["device_id"] = "1074735451"
                
                # 生成随机设备UUID
                device_uuid = generate_secure_device_uuid()
                
                # 添加设备UUID到token信息
                token_info["device_uuid"] = device_uuid
                
                print("========================================================================================================================")
                print(f"Token信息已准备好: {token_info}")
                
                # 返回token信息
                return token_info
                    # json_data = {"quantity":1,"slip_percent":0.0,"symbol":"MSFT","security_name":"微软","symbol_type":1,"is_marginable":"yes","side":"BUY","time_in_force":"DAY","currency":"USD","order_type":"LMT","limit_price":423.99,"outside_rth":"2"}
                    # http_requests.base_url = 'http://192.168.110.81:9080'
                    # http_requests.headers["host"] = "dev.common-order.biya.in"
                    # response = http_requests.post('/api/v1/stock/orderCreate?lang=zh-cn&language=zh-cn',json=json_data)
                    # if response:
                    #     print(response.text)


def generate_secure_device_uuid(length=32):
    # 定义字符集，包括大小写字母和数字
    characters = string.ascii_letters + string.digits
    # 使用 secrets.choice 从字符集中随机选择字符
    device_uuid = ''.join(secrets.choice(characters) for _ in range(length))
    return device_uuid
if __name__ == '__main__':
    # print(f"Generated Secure Device UUID: {generate_secure_device_uuid()}")
    LoginUser(base_url='http://192.168.110.81:9080',
            headers={
                'User-Agent': 'android(14)',
                'Content-Type': 'application/json',
                'Accept': '*/*',
                'device-uuid': "249e9532972bc3d84865ed6b4b1859123",
                'Connection': 'keep-alive',
                'Accept-Language': 'zh-Hans;q=1',
                'byplatform': 'android',
                'device-id': '',
                'AppVersionName': '2.8.600',
                'Machine': 'samsung-SM-S9010,14,o',
                'host': 'dev.gapi-user.biya.in',
                'Authorization': ''
            }).get_token(email='option068@teml.net', pwd='by123456')
    # value=""
    # while True:
    #     redis_tool = RedisHelper()
    #     redis_tool.switch_db(15)  # 切换到 Redis 数据库索引 1
    #     value = redis_tool.get_key('option066@teml.net_wallet_login')
    #     print(f"key1 的值是: {value}")
    #     if value:
    #         print("=========================================")
    #         break
