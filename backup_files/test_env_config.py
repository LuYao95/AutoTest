# -*- coding: utf-8 -*-
"""
测试环境配置模块
"""

import sys
sys.path.append('.')

from src.config.env_config import (
    get_api_base_url, get_api_host, get_api_url, 
    get_db_config, set_current_env, load_env_config
)

def main():
    """主函数"""
    # 加载环境配置
    load_env_config()
    
    # 测试获取API基础地址
    print("API基础地址:")
    print(f"  市场API: {get_api_base_url('market')}")
    print(f"  订单API: {get_api_base_url('order')}")
    print(f"  用户API: {get_api_base_url('user')}")
    print(f"  持仓API: {get_api_base_url('position')}")
    print()
    
    # 测试获取API host
    print("API host:")
    print(f"  市场API: {get_api_host('market')}")
    print(f"  订单API: {get_api_host('order')}")
    print(f"  用户API: {get_api_host('user')}")
    print(f"  持仓API: {get_api_host('position')}")
    print()
    
    # 测试获取API URL
    print("API URL:")
    print(f"  市场价格API: {get_api_url('market', 'market_price', query_params={'symbol': 'GC2512', 'lang': 'zh-cn', 'language': 'zh-cn'})}")
    print(f"  下单API: {get_api_url('order', 'order_create', query_params={'lang': 'zh-cn', 'language': 'zh-cn'})}")
    print(f"  获取持仓API: {get_api_url('position', 'get_position_list', query_params={'lang': 'zh-cn', 'language': 'zh-cn'})}")
    print(f"  一键全平API: {get_api_url('position', 'close_position_all', query_params={'lang': 'zh-cn', 'language': 'zh-cn'})}")
    print()
    
    # 测试获取数据库配置
    print("数据库配置:")
    print(f"  MySQL: {get_db_config('mysql')}")
    print(f"  Redis: {get_db_config('redis')}")
    print()

if __name__ == "__main__":
    main()
