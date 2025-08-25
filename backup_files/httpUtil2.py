"""
HTTP请求工具类，用于发送HTTP请求
"""

import requests
import logging
import json
import time
from typing import Dict, Any, Optional

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)
# 已由logger_config导入
# logger = logging.getLogger(__name__)

class HttpRequests:
    """HTTP请求工具类"""
    
    def __init__(self, base_url: str = None, headers: Dict[str, str] = None, timeout: int = 30):
        """
        初始化HTTP请求工具类
        
        参数:
        - base_url: 基础URL
        - headers: 请求头
        - timeout: 超时时间（秒）
        """
        self.base_url = base_url or ""
        self.headers = headers or {}
        self.timeout = timeout
        self.session = requests.Session()
        
        # 如果提供了headers，设置到session中
        if headers:
            self.session.headers.update(headers)
    
    def get(self, path: str, params: Dict = None, **kwargs) -> Optional[requests.Response]:
        """
        发送GET请求
        
        参数:
        - path: 请求路径
        - params: 查询参数
        - **kwargs: 其他参数，传递给requests.get
        
        返回:
        - requests.Response对象或None（如果请求失败）
        """
        url = self._build_url(path)
        try:
            start_time = time.time()
            response = self.session.get(
                url, 
                params=params, 
                headers=self.headers,
                timeout=self.timeout,
                **kwargs
            )
            elapsed = time.time() - start_time
            
            self._log_request("GET", url, params, None, response, elapsed)
            return response
        except Exception as e:
            logger.error(f"GET请求异常: {url}, 错误: {str(e)}")
            return None
    
    def post(self, path: str, data: Dict = None, json: Dict = None, **kwargs) -> Optional[requests.Response]:
        """
        发送POST请求
        
        参数:
        - path: 请求路径
        - data: 表单数据
        - json: JSON数据
        - **kwargs: 其他参数，传递给requests.post
        
        返回:
        - requests.Response对象或None（如果请求失败）
        """
        url = self._build_url(path)
        try:
            start_time = time.time()
            response = self.session.post(
                url, 
                data=data, 
                json=json, 
                headers=self.headers,
                timeout=self.timeout,
                **kwargs
            )
            elapsed = time.time() - start_time
            
            self._log_request("POST", url, None, json or data, response, elapsed)
            return response
        except Exception as e:
            logger.error(f"POST请求异常: {url}, 错误: {str(e)}")
            return None
    
    def put(self, path: str, data: Dict = None, json: Dict = None, **kwargs) -> Optional[requests.Response]:
        """
        发送PUT请求
        
        参数:
        - path: 请求路径
        - data: 表单数据
        - json: JSON数据
        - **kwargs: 其他参数，传递给requests.put
        
        返回:
        - requests.Response对象或None（如果请求失败）
        """
        url = self._build_url(path)
        try:
            start_time = time.time()
            response = self.session.put(
                url, 
                data=data, 
                json=json, 
                headers=self.headers,
                timeout=self.timeout,
                **kwargs
            )
            elapsed = time.time() - start_time
            
            self._log_request("PUT", url, None, json or data, response, elapsed)
            return response
        except Exception as e:
            logger.error(f"PUT请求异常: {url}, 错误: {str(e)}")
            return None
    
    def delete(self, path: str, **kwargs) -> Optional[requests.Response]:
        """
        发送DELETE请求
        
        参数:
        - path: 请求路径
        - **kwargs: 其他参数，传递给requests.delete
        
        返回:
        - requests.Response对象或None（如果请求失败）
        """
        url = self._build_url(path)
        try:
            start_time = time.time()
            response = self.session.delete(
                url, 
                headers=self.headers,
                timeout=self.timeout,
                **kwargs
            )
            elapsed = time.time() - start_time
            
            self._log_request("DELETE", url, None, None, response, elapsed)
            return response
        except Exception as e:
            logger.error(f"DELETE请求异常: {url}, 错误: {str(e)}")
            return None
    
    def _build_url(self, path: str) -> str:
        """构建完整URL"""
        if path.startswith(('http://', 'https://')):
            return path
        
        # 确保base_url不以/结尾，path以/开头
        base = self.base_url.rstrip('/')
        path = path if path.startswith('/') else f'/{path}'
        
        return f"{base}{path}"
    
    def _log_request(self, method: str, url: str, params: Dict, body: Any, response: requests.Response, elapsed: float) -> None:
        """记录请求日志"""
        try:
            # 构建日志信息
            log_data = {
                "method": method,
                "url": url,
                "status_code": response.status_code if response else None,
                "elapsed": f"{elapsed:.3f}s",
                "params": params,
                "headers": dict(self.headers),
                "request_body": body
            }
            
            # 尝试解析响应JSON
            try:
                if response and response.text:
                    if 'application/json' in response.headers.get('Content-Type', ''):
                        log_data["response"] = response.json()
                    else:
                        # 限制响应文本长度
                        log_data["response_text"] = response.text[:500] + ('...' if len(response.text) > 500 else '')
            except:
                log_data["response_text"] = response.text[:500] + ('...' if len(response.text) > 500 else '') if response else None
            
            # 根据状态码决定日志级别
            if response and response.status_code < 400:
                logger.debug(f"请求成功: {json.dumps(log_data, ensure_ascii=False)}")
            else:
                logger.warning(f"请求失败: {json.dumps(log_data, ensure_ascii=False)}")
                
        except Exception as e:
            logger.error(f"记录请求日志时出错: {str(e)}")
