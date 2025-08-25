# -*- coding: utf-8 -*-
"""
环境配置文件
用于统一管理不同环境的API接口地址和host配置
"""

import os
import json
import logging

# 使用直接日志模块，避免循环导入
from src.utils.direct_logger import get_module_logger

# 获取日志记录器
logger = get_module_logger("env_config")

# 环境类型
ENV_DEV = "dev"       # 开发环境
ENV_TEST = "test"     # 测试环境
ENV_PROD = "prod"     # 生产环境

# 当前环境（默认为开发环境）
CURRENT_ENV = ENV_DEV

# 环境配置文件路径
ENV_CONFIG_FILE = "env_config.json"

# 默认环境配置
DEFAULT_ENV_CONFIG = {
    ENV_DEV: {
        # API基础地址
        "api_base_urls": {
            "market": "http://192.168.110.190:32035",  # 行情API基础地址
            "order": "http://192.168.110.81:9080",     # 订单API基础地址
            "user": "http://192.168.110.81:9080",      # 用户API基础地址
            "position": "http://192.168.110.81:9080"   # 持仓API基础地址
        },
        # API请求头host配置
        "api_hosts": {
            "market": "dev.gapi-futures-market.biya.in",  # 行情API host
            "order": "dev.gapi-futures-order.biya.in",    # 订单API host
            "user": "dev.gapi-user.biya.in",              # 用户API host
            "position": "dev.gapi-futures-contract.biya.in"  # 持仓API host
        },
        # 数据库配置
        "db_config": {
            "mysql": {
                "host": "192.168.110.81",
                "port": 13306,
                "database": "wallet_depot",
                "user": "root",
                "password": "biya1234"
            },
            "redis": {
                "host": "192.168.110.81",
                "port": 16379,
                "password": "biya1234",
                "db": 15
            }
        }
    },
    ENV_TEST: {
        # 测试环境配置（需要根据实际情况填写）
        "api_base_urls": {
            "market": "http://test-api.example.com",
            "order": "http://test-api.example.com",
            "user": "http://test-api.example.com",
            "position": "http://test-api.example.com"
        },
        "api_hosts": {
            "market": "test.gapi-futures-market.example.com",
            "order": "test.gapi-futures-order.example.com",
            "user": "test.gapi-user.example.com",
            "position": "test.gapi-futures-contract.example.com"
        },
        "db_config": {
            "mysql": {
                "host": "test-db.example.com",
                "port": 3306,
                "database": "wallet_depot",
                "user": "test_user",
                "password": "test_password"
            },
            "redis": {
                "host": "test-redis.example.com",
                "port": 6379,
                "password": "test_password",
                "db": 0
            }
        }
    },
    ENV_PROD: {
        # 生产环境配置（需要根据实际情况填写）
        "api_base_urls": {
            "market": "https://api.example.com",
            "order": "https://api.example.com",
            "user": "https://api.example.com",
            "position": "https://api.example.com"
        },
        "api_hosts": {
            "market": "gapi-futures-market.example.com",
            "order": "gapi-futures-order.example.com",
            "user": "gapi-user.example.com",
            "position": "gapi-futures-contract.example.com"
        },
        "db_config": {
            "mysql": {
                "host": "db.example.com",
                "port": 3306,
                "database": "wallet_depot",
                "user": "prod_user",
                "password": "prod_password"
            },
            "redis": {
                "host": "redis.example.com",
                "port": 6379,
                "password": "prod_password",
                "db": 0
            }
        }
    }
}

# API路径配置
API_PATHS = {
    "market_price": "/futures/marketPrice",
    "order_create": "/api/v1/order/create",
    "order_cancel": "/futures/order/cancel",
    "cancel_all_orders": "/api/v1/order/cancelOrder",
    "get_position_list": "/api/v1/futures-contract/asset/get-position-list",
    "close_position_all": "/api/v1/futures-contract/asset/close-position-all",
    "login_code": "/api/nt/v1/login/code",
    "login_email": "/api/nt/v1/login/emailV2",
    "token_refresh": "/api/nt/v1/token/refresh"
}

def load_env_config():
    """
    加载环境配置
    如果配置文件存在，则从文件加载，否则使用默认配置
    """
    global CURRENT_ENV
    
    try:
        # 尝试从环境变量读取当前环境
        env_from_env = os.environ.get("FUTURES_TEST_ENV")
        if env_from_env and env_from_env in [ENV_DEV, ENV_TEST, ENV_PROD]:
            CURRENT_ENV = env_from_env
            logger.info(f"从环境变量加载环境配置: {CURRENT_ENV}")
        
        # 尝试从配置文件读取
        if os.path.exists(ENV_CONFIG_FILE):
            with open(ENV_CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
                # 如果文件中指定了当前环境，则使用文件中的设置
                if "current_env" in config and config["current_env"] in [ENV_DEV, ENV_TEST, ENV_PROD]:
                    CURRENT_ENV = config["current_env"]
                # 合并配置
                for env in [ENV_DEV, ENV_TEST, ENV_PROD]:
                    if env in config:
                        # 深度合并配置
                        deep_merge(DEFAULT_ENV_CONFIG[env], config[env])
            logger.info(f"从配置文件加载环境配置: {CURRENT_ENV}")
        else:
            logger.info(f"使用默认环境配置: {CURRENT_ENV}")
    except Exception as e:
        logger.error(f"加载环境配置失败: {e}")
        logger.info(f"使用默认环境配置: {CURRENT_ENV}")

def deep_merge(dict1, dict2):
    """
    深度合并两个字典
    dict1会被dict2中的值更新
    """
    for key, value in dict2.items():
        if key in dict1 and isinstance(dict1[key], dict) and isinstance(value, dict):
            deep_merge(dict1[key], value)
        else:
            dict1[key] = value

def save_env_config():
    """
    保存环境配置到文件
    """
    try:
        config = {
            "current_env": CURRENT_ENV,
            ENV_DEV: DEFAULT_ENV_CONFIG[ENV_DEV],
            ENV_TEST: DEFAULT_ENV_CONFIG[ENV_TEST],
            ENV_PROD: DEFAULT_ENV_CONFIG[ENV_PROD]
        }
        with open(ENV_CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        logger.info(f"环境配置已保存到文件: {ENV_CONFIG_FILE}")
    except Exception as e:
        logger.error(f"保存环境配置失败: {e}")

def get_current_env():
    """
    获取当前环境
    
    返回:
    - 当前环境类型，可能的值为 ENV_DEV, ENV_TEST, ENV_PROD
    """
    return CURRENT_ENV

def set_current_env(env):
    """
    设置当前环境
    
    参数:
    - env: 环境类型，可选值为 ENV_DEV, ENV_TEST, ENV_PROD
    """
    global CURRENT_ENV
    if env in [ENV_DEV, ENV_TEST, ENV_PROD]:
        CURRENT_ENV = env
        logger.info(f"当前环境已设置为: {CURRENT_ENV}")
        # 保存配置
        save_env_config()
    else:
        logger.error(f"无效的环境类型: {env}")

def get_api_base_url(api_type):
    """
    获取API基础地址
    
    参数:
    - api_type: API类型，可选值为 'market', 'order', 'user', 'position'
    
    返回:
    - API基础地址
    """
    return DEFAULT_ENV_CONFIG[CURRENT_ENV]["api_base_urls"].get(api_type, "")

def get_api_host(api_type):
    """
    获取API host
    
    参数:
    - api_type: API类型，可选值为 'market', 'order', 'user', 'position'
    
    返回:
    - API host
    """
    return DEFAULT_ENV_CONFIG[CURRENT_ENV]["api_hosts"].get(api_type, "")

def get_api_url(api_type, api_path_key, **kwargs):
    """
    获取完整的API URL
    
    参数:
    - api_type: API类型，可选值为 'market', 'order', 'user', 'position'
    - api_path_key: API路径键名，对应API_PATHS中的键
    - kwargs: URL参数，将会被格式化到路径中
    
    返回:
    - 完整的API URL
    """
    base_url = get_api_base_url(api_type)
    path = API_PATHS.get(api_path_key, "")
    
    # 格式化路径
    if kwargs:
        path = path.format(**kwargs)
    
    # 添加查询参数
    query_params = kwargs.get("query_params", {})
    if query_params:
        query_string = "&".join([f"{k}={v}" for k, v in query_params.items()])
        if "?" in path:
            path = f"{path}&{query_string}"
        else:
            path = f"{path}?{query_string}"
    
    return f"{base_url}{path}"

def get_db_config(db_type):
    """
    获取数据库配置
    
    参数:
    - db_type: 数据库类型，可选值为 'mysql', 'redis'
    
    返回:
    - 数据库配置字典
    """
    return DEFAULT_ENV_CONFIG[CURRENT_ENV]["db_config"].get(db_type, {})

def create_example_env_config():
    """
    创建示例环境配置文件
    """
    if not os.path.exists(ENV_CONFIG_FILE):
        save_env_config()
        logger.info(f"已创建示例环境配置文件: {ENV_CONFIG_FILE}")

# 初始化加载环境配置
load_env_config()