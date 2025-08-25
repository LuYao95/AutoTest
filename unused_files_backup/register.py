import time
from datetime import datetime, timezone
from time import sleep

from httpUtil2 import HttpRequests
from optiontest import encryption_parameter_for_go
from redisUtil import RedisHelper
class CreateUser:
    def __init__(self, base_url=None, headers=None):
        self.base_url = base_url
        self.headers = headers or {}


    def register(self,email,pwd,redis,invited):
        http_requests = HttpRequests(
            base_url=self.base_url,
            headers=self.headers
        )
        json_data = {"email":email}
        response = http_requests.post('/api/nt/v1/registerCode?lang=zh-cn&language=zh-cn', json=json_data)
        if response:
            print(response.text)
            if response.json()["code"] != 200:
                return
            # redis_tool = RedisHelper()
            # redis_tool.switch_db(15)  # 切换到 Redis 数据库索引 1 _wallet_register
            # value = redis_tool.get_key(key)
            # print(f"key1 的值是: {value}")
            value = ""
            redis_tool = RedisHelper(redis["host"], redis["port"], redis["pwd"], redis["db"])
            while True:
                # redis_tool.switch_db(15)  # 切换到 Redis 数据库索引 1
                print(f"请求key: {email+'_wallet_register'}")
                value = redis_tool.get_key(email+'_wallet_register')
                # value = redis_tool.get_key(key)
                if value:
                    print("===================获取到验证码======================")
                    print(f"key1 的值是: {value}")
                    break

            json_data = {"code":value,"email":email}
            response = http_requests.post('/api/nt/v1/registerCheckCode?lang=zh-cn&language=zh-cn', json=json_data)
            if response:
                print(response.text)
                sample_parameters = {
                    "email": email,
                    "code": value,
                    "password": pwd,
                    "password_confirm": pwd,
                    "invited":invited,
                    "is_login":1
                }
                encrypted_parameters = encryption_parameter_for_go(sample_parameters)
                if encrypted_parameters:
                    response = http_requests.post('/api/nt/v1/register?lang=zh-cn&language=zh-cn', json=encrypted_parameters)
                    if response:
                        print(response.text)
if __name__ == '__main__':
    # CreateUser(base_url='http://192.168.110.81:9080',
    #         headers={
    #             'User-Agent': 'android(14)',
    #             'Content-Type': 'application/json',
    #             'Accept': '*/*',
    #             'device-uuid': "249e9532972bc3d84865ed6b4b1859123",
    #             'Connection': 'keep-alive',
    #             'Accept-Language': 'zh-Hans;q=1',
    #             'byplatform': 'android',
    #             'device-id': '',
    #             'AppVersionName': '2.8.600',
    #             'Machine': 'samsung-SM-S9010,14,o',
    #             'Host': 'dev.gapi-user.biya.in',
    #             'Authorization': ''
    #         }).register(email='option067@teml.net', pwd='by123456')
    value=""
    while True:
        redis_tool = RedisHelper()
        redis_tool.switch_db(15)  # 切换到 Redis 数据库索引 1
        value = redis_tool.get_key('option066@teml.net_wallet_login')
        print(f"key1 的值是: {value}")
        if value:
            print("=========================================")
            break

