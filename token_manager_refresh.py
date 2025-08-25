    def refresh_token(self, user_id: str, token_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        刷新token
        
        参数:
        - user_id: 用户ID
        - token_info: 当前token信息
        
        返回:
        - 新的token信息字典，如果刷新失败则返回None
        """
        try:
            logger.info(f"开始刷新用户 {user_id} 的token")
            
            # 构建请求头
            headers = {
                'User-Agent': 'android(14)',
                'Content-Type': 'application/json',
                'Accept': '*/*',
                'device-uuid': token_info.get('device_uuid', ''),
                'Connection': 'keep-alive',
                'Accept-Language': 'zh-Hans;q=1',
                'byplatform': 'android',
                'device-id': token_info.get('device_id', ''),
                'AppVersionName': '2.8.600',
                'Machine': 'samsung-SM-S9010,14,o',
                'host': 'dev.gapi-user.biya.in',
                'Authorization': token_info.get('Authorization', ''),
                'refresh-token': token_info.get('refresh_token', '')
            }
            
            # 调用刷新接口
            import requests
            import json
            
            url = 'http://192.168.110.81:9080/api/nt/v1/token/refresh?lang=zh-cn&language=zh-cn'
            
            logger.debug(f"发送token刷新请求: {url}")
            logger.debug(f"请求头: {json.dumps(headers, ensure_ascii=False)}")
            
            try:
                response = requests.post(url, headers=headers, json={}, timeout=10)
                
                # 记录响应信息
                logger.debug(f"响应状态码: {response.status_code}")
                logger.debug(f"响应头: {json.dumps(dict(response.headers), ensure_ascii=False)}")
                
                # 特别记录X-Request头
                if 'X-Request' in response.headers:
                    logger.info(f"X-Request: {response.headers['X-Request']}")
                
                if response.status_code == 200:
                    result = response.json()
                    logger.debug(f"响应体: {json.dumps(result, ensure_ascii=False)}")
                    
                    if result.get('code') == 200:
                        # 刷新成功
                        data = result.get('data', {})
                        
                        # 更新token信息
                        new_token_info = token_info.copy()  # 复制原来的token信息
                        
                        if data.get('access_token'):
                            new_token_info['Authorization'] = f"Bearer {data['access_token']}"
                            logger.info(f"更新Authorization token: {data['access_token'][:20]}...")
                        
                        if data.get('refresh_token'):
                            new_token_info['refresh_token'] = data['refresh_token']
                            logger.info(f"更新refresh token: {data['refresh_token'][:20]}...")
                        
                        # 解析JWT的第二部分(payload)
                        try:
                            import base64
                            
                            auth_token = data.get('access_token', '')
                            if auth_token:
                                # 解析JWT的第二部分(payload)
                                payload = auth_token.split('.')[1]
                                # 添加必要的padding
                                payload += '=' * ((4 - len(payload) % 4) % 4)
                                decoded_payload = base64.b64decode(payload).decode('utf-8')
                                token_data = json.loads(decoded_payload)
                                
                                # 获取过期时间
                                exp_time = token_data.get('exp', 0)
                                new_token_info['exp'] = exp_time
                                
                                logger.info(f"新token过期时间: {datetime.fromtimestamp(exp_time)}")
                        except Exception as e:
                            logger.error(f"解析token失败: {e}")
                        
                        logger.info(f"用户 {user_id} 的token刷新成功")
                        return new_token_info
                    else:
                        logger.error(f"刷新token失败: {result.get('msg')}")
                else:
                    logger.error(f"刷新token请求失败，状态码: {response.status_code}")
                    logger.error(f"错误响应: {response.text}")
            except Exception as e:
                logger.error(f"发送刷新请求异常: {e}")
            
            # 如果刷新失败，尝试重新登录
            logger.warning(f"刷新token失败，尝试重新登录")
            
            # 从用户凭证中获取邮箱和密码
            try:
                with open("user_credentials.json", "r") as f:
                    user_credentials = json.load(f)
                
                # 查找匹配的用户
                user_credential = None
                for credential in user_credentials:
                    if str(credential.get('id')) == str(user_id):
                        user_credential = credential
                        break
                
                if user_credential:
                    email = user_credential.get('email')
                    password = user_credential.get('password', 'by123456')  # 默认密码
                    
                    logger.info(f"尝试重新登录用户: {email}")
                    return self.login_user(email, password)
                else:
                    logger.error(f"找不到用户ID {user_id} 的凭证信息")
            except Exception as e:
                logger.error(f"重新登录异常: {e}")
            
            return None
        except Exception as e:
            logger.error(f"刷新token异常: {e}")
            return None

