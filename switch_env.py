# -*- coding: utf-8 -*-
"""
环境切换脚本
用于切换测试环境（开发、测试、生产）
"""

import os
import sys
import json
import argparse
import logging

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)

# 环境类型
ENV_DEV = "dev"       # 开发环境
ENV_TEST = "test"     # 测试环境
ENV_PROD = "prod"     # 生产环境

# 环境配置文件路径
ENV_CONFIG_FILE = "env_config.json"

def load_env_config():
    """
    加载环境配置
    
    返回:
    - 环境配置字典
    """
    try:
        if os.path.exists(ENV_CONFIG_FILE):
            with open(ENV_CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
                return config
        else:
            logger.error(f"环境配置文件不存在: {ENV_CONFIG_FILE}")
            return None
    except Exception as e:
        logger.error(f"加载环境配置失败: {e}")
        return None

def save_env_config(config):
    """
    保存环境配置
    
    参数:
    - config: 环境配置字典
    
    返回:
    - 成功返回True，失败返回False
    """
    try:
        with open(ENV_CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        logger.info(f"环境配置已保存到文件: {ENV_CONFIG_FILE}")
        return True
    except Exception as e:
        logger.error(f"保存环境配置失败: {e}")
        return False

def get_current_env():
    """
    获取当前环境
    
    返回:
    - 当前环境类型，如果获取失败则返回None
    """
    config = load_env_config()
    if config and "current_env" in config:
        return config["current_env"]
    return None

def set_current_env(env):
    """
    设置当前环境
    
    参数:
    - env: 环境类型，可选值为 ENV_DEV, ENV_TEST, ENV_PROD
    
    返回:
    - 成功返回True，失败返回False
    """
    if env not in [ENV_DEV, ENV_TEST, ENV_PROD]:
        logger.error(f"无效的环境类型: {env}")
        return False
    
    config = load_env_config()
    if not config:
        logger.error("加载环境配置失败")
        return False
    
    # 更新当前环境
    config["current_env"] = env
    
    # 保存配置
    return save_env_config(config)

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='切换测试环境')
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--env', choices=[ENV_DEV, ENV_TEST, ENV_PROD], help='要切换的环境类型')
    group.add_argument('--show', action='store_true', help='显示当前环境')
    
    args = parser.parse_args()
    
    if args.show:
        current_env = get_current_env()
        if current_env:
            print(f"当前环境: {current_env}")
        else:
            print("未设置当前环境或获取失败")
    else:
        if set_current_env(args.env):
            print(f"已切换到环境: {args.env}")
        else:
            print(f"切换环境失败: {args.env}")
            return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())