"""
用户凭证配置
"""

import os
import json
import logging

# 配置日志
logger = logging.getLogger(__name__)

# 开平仓模式用户凭证文件
OC_USER_CREDENTIALS_FILE = "oc_user_credentials.json"

# 买卖模式用户凭证文件
BS_USER_CREDENTIALS_FILE = "bs_user_credentials.json"

def load_user_credentials(mode="OC"):
    """
    加载用户凭证
    
    参数:
    - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)
    
    返回:
    - 用户凭证列表
    """
    file_path = OC_USER_CREDENTIALS_FILE if mode == "OC" else BS_USER_CREDENTIALS_FILE
    
    try:
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                credentials = json.load(f)
                logger.info(f"从文件加载了 {len(credentials)} 个{mode}模式用户凭证")
                return credentials
        else:
            logger.warning(f"{mode}模式用户凭证文件 {file_path} 不存在")
            return []
    except Exception as e:
        logger.error(f"加载{mode}模式用户凭证文件失败: {e}")
        return []

def create_example_credentials(file_path, mode="OC"):
    """
    创建示例用户凭证文件
    
    参数:
    - file_path: 文件路径
    - mode: 交易模式，"OC"(开平仓模式)或"BS"(买卖模式)
    """
    if mode == "OC":
        example_credentials = [
            {"id": 1001, "email": "user1@example.com", "password": "password1", "mode": "OC"},
            {"id": 1002, "email": "user2@example.com", "password": "password2", "mode": "OC"},
            {"id": 1003, "email": "user3@example.com", "password": "password3", "mode": "OC"}
        ]
        logger.info(f"已创建示例开平仓模式用户凭证文件: {file_path}")
    else:  # BS模式
        example_credentials = [
            {"id": 2001, "email": "user4@example.com", "password": "password4", "mode": "BS"},
            {"id": 2002, "email": "user5@example.com", "password": "password5", "mode": "BS"},
            {"id": 2003, "email": "user6@example.com", "password": "password6", "mode": "BS"}
        ]
        logger.info(f"已创建示例买卖模式用户凭证文件: {file_path}")
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(example_credentials, f, indent=2)
