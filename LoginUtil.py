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
        http_requests = HttpRequests(
            base_url=self.base_url,
            headers=self.headers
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
            response = http_requests.post('/api/nt/v1/login/emailV2?lang=zh-cn&language=zh-cn', json=encrypted_parameters)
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
                
                if str(data["data"]["access_token"]).strip():
                    # headers["Authorization"] = data["data"]["access_token"]
                    http_requests.headers["Authorization"] = "Bearer " + data["data"]["access_token"]
                if str(data["data"].get("refresh_token", "")).strip():
                    # headers["refresh-token"] = data["data"]["refresh_token"]
                    http_requests.headers["refresh-token"] = data["data"]["refresh_token"]
                else:
                    print("⚠️ 登录响应中没有refresh_token，使用默认值")
                    http_requests.headers["refresh-token"] = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3NTUzNDM0OTcsImlhdCI6MTc1Mjc1MTQ5NywianRpIjoiZGUwZWQ4NDUtM2M4YS00Yjk3LWFlMTctZGZlZTgxZTgwODc1In0.ZZvkf_hXfLddKrtttpjiDH0uJa9XO9EgT2IDEWSuVoI"
                
                if str(data["data"].get("device_id", "")).strip():
                    http_requests.headers["device-id"] = str(data["data"]["device_id"])
                else:
                    print("⚠️ 登录响应中没有device_id，使用默认值")
                    http_requests.headers["device-id"] = "1074735451"
                
                http_requests.base_url='http://192.168.110.81:9080'
                http_requests.headers["host"] = 'dev.gapi-asset-isolation.biya.in'
                http_requests.headers["device-uuid"] = generate_secure_device_uuid()
                response = http_requests.post('/api/v1/asset/shares/holding/list')
                print("========================================================================================================================")
                print(http_requests.headers)
                if response:
                    print(response.text)
                    return {"Authorization":http_requests.headers["Authorization"],"refresh-token":http_requests.headers["refresh-token"],"device_id":http_requests.headers["device-id"],"device_uuid":http_requests.headers["device-uuid"]}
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
