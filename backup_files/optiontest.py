"""
参数加密工具，用于API请求参数加密
"""

import json
import base64
import logging
from typing import Any, Dict, Optional

# 尝试导入加密库，如果不存在则提供错误信息
try:
    from cryptography.hazmat.primitives import serialization, hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.backends import default_backend
except ImportError:
    print("缺少必要的加密库。请安装: pip install cryptography")
    raise

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)
# 已由logger_config导入
# logger = logging.getLogger(__name__)

# 定义RSA公钥
RSA_PUBLIC_KEY = (
    "MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA2HUyEDqDxGAfY2e4H0HprG9AzmtiKL1pUD2M0KuvPsQpHuseNJjVNFbl9FL/2reEFBPWaGXwspXaeV9e0MFmn8v/XIPuvvw7e8xZa6istuVFeQvvrtuRsx5LMIC2D4z8PjoAfjvMSHtWVt+rbu1I/ai8hlBsqbnbvbC8jlQ+26zm7Th078nNa2IT6UEgffuP1Jjzo6tS33k6D0bqYbpqFII7b2KlZ3fETOmJ7oLojdI4G0YJxo/DjT6dJp8Sg6XtyDFekKPwl1pQosMQMyM5IKcleeAfYqjXhO/mrP6sA/nupiq7YH4MFBiwrAjpfkPXTxlbXVedHDO418AOAvjUmwIDAQAB"
)

def json_string_compact_format(dic_json: Dict[Any, Any]) -> Optional[str]:
    """
    将字典转换为紧凑的JSON字符串，没有不必要的空白。

    参数:
        dic_json (Dict[Any, Any]): 要转换的字典。

    返回:
        Optional[str]: 紧凑的JSON字符串，如果转换失败则返回None。
    """
    if not isinstance(dic_json, dict):
        logger.error("输入不是字典")
        return None

    try:
        # separators=(',', ':') 移除逗号和冒号后的空格
        return json.dumps(dic_json, separators=(',', ':'))
    except (TypeError, ValueError) as e:
        logger.error(f"JSON序列化错误: {e}")
        return None

def encryption_parameter_for_go(parameter: Dict[Any, Any]) -> Optional[Dict[str, str]]:
    """
    使用RSA加密给定参数并以修改后的Base64格式编码。

    参数:
        parameter (Dict[Any, Any]): 要加密的参数。

    返回:
        Optional[Dict[str, str]]: 包含加密数据的字典，如果加密失败则返回None。
    """
    # 将字典转换为JSON字符串
    parameter_string = json_string_compact_format(parameter)
    if parameter_string is None:
        logger.error("无法将参数转换为JSON字符串")
        return None

    try:
        # 加载RSA公钥
        public_key_pem = f"-----BEGIN PUBLIC KEY-----\n{RSA_PUBLIC_KEY}\n-----END PUBLIC KEY-----"
        public_key = serialization.load_pem_public_key(
            public_key_pem.encode('utf-8'),
            backend=default_backend()
        )
    except ValueError as e:
        logger.error(f"公钥加载错误: {e}")
        return None

    try:
        # 使用RSA和PKCS1v15填充加密JSON字符串
        rsa_data = public_key.encrypt(
            parameter_string.encode('utf-8'),
            padding.PKCS1v15()
        )
    except Exception as e:
        logger.error(f"RSA加密错误: {e}")
        return None

    # 将加密数据编码为Base64
    base64_string = base64.b64encode(rsa_data).decode('utf-8')

    # 修改Base64字符串：删除填充'='，将'/'替换为'_'，将'+'替换为'-'
    modified_base64 = base64_string.rstrip('=').replace('/', '_').replace('+', '-')

    logger.debug(f"加密前参数：{parameter_string}")
    logger.debug(f"加密后参数：{modified_base64}")

    # 返回所需格式的加密数据
    return {"encrypt_data": modified_base64}

# 测试代码
if __name__ == "__main__":
    # 示例字典加密
    sample_parameters = {
        "username": "test@example.com",
        "password": "password123",
        "timestamp": "2025-01-08T12:34:56Z"
    }

    encrypted_parameters = encryption_parameter_for_go(sample_parameters)
    if encrypted_parameters:
        print("加密参数:", encrypted_parameters)
    else:
        print("加密失败。")