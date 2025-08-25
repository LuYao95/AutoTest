#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试配置整合后的功能
"""

import os
import json
import sys
from pprint import pprint

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_config_imports():
    """测试配置导入"""
    print("=== 测试配置导入 ===")
    
    # 导入环境配置
    try:
        from src.config import (
            get_current_env, set_current_env, get_api_base_url, 
            get_api_host, ENV_DEV, ENV_TEST, ENV_PROD
        )
        print("✓ 环境配置导入成功")
        print(f"当前环境: {get_current_env()}")
        print(f"市场API基础URL: {get_api_base_url('market')}")
        print(f"订单API Host: {get_api_host('order')}")
    except ImportError as e:
        print(f"✗ 环境配置导入失败: {e}")
    
    # 导入价格步长配置
    try:
        from src.config import (
            SYMBOL_CONFIG, get_symbol_config, get_price_step, 
            get_price_offset, calculate_adjusted_price
        )
        print("\n✓ 价格步长配置导入成功")
        print(f"GC2512价格步长: {get_price_step('GC2512')}")
        print(f"ZC2512价格偏移量: {get_price_offset('ZC2512')}")
        print(f"SI2512调整后价格(39.295): {calculate_adjusted_price('SI2512', 39.295)}")
    except ImportError as e:
        print(f"✗ 价格步长配置导入失败: {e}")
    
    # 导入标的列表配置
    try:
        from src.config import (
            get_symbols_config, get_symbols, get_default_symbol, 
            DEFAULT_SYMBOLS_CONFIG
        )
        print("\n✓ 标的列表配置导入成功")
        print(f"默认标的: {get_default_symbol()}")
        print(f"标的列表长度: {len(get_symbols())}")
        print(f"前5个标的: {get_symbols()[:5]}")
    except ImportError as e:
        print(f"✗ 标的列表配置导入失败: {e}")
    
    # 导入测试配置
    try:
        from src.config import (
            TEST_MODE_PERFORMANCE, TEST_MODE_FATIGUE,
            DEFAULT_CONFIG, TEST_CONFIG, SYMBOLS_CONFIG
        )
        print("\n✓ 测试配置导入成功")
        print(f"性能测试等待时间: {TEST_CONFIG[TEST_MODE_PERFORMANCE]['wait_time_min']}-{TEST_CONFIG[TEST_MODE_PERFORMANCE]['wait_time_max']}秒")
        print(f"疲劳测试等待时间: {TEST_CONFIG[TEST_MODE_FATIGUE]['wait_time_min']}-{TEST_CONFIG[TEST_MODE_FATIGUE]['wait_time_max']}秒")
    except ImportError as e:
        print(f"✗ 测试配置导入失败: {e}")

def test_config_consistency():
    """测试配置一致性"""
    print("\n=== 测试配置一致性 ===")
    
    # 测试环境配置一致性
    try:
        from src.config import get_current_env
        
        # 读取env_config.json
        with open("env_config.json", "r", encoding="utf-8") as f:
            env_config = json.load(f)
        
        # 比较当前环境
        if get_current_env() == env_config.get("current_env"):
            print(f"✓ 环境配置一致: {get_current_env()}")
        else:
            print(f"✗ 环境配置不一致: {get_current_env()} vs {env_config.get('current_env')}")
    except Exception as e:
        print(f"✗ 环境配置一致性测试失败: {e}")
    
    # 测试标的列表一致性
    try:
        from src.config import get_symbols, get_default_symbol
        
        # 读取futures_symbols.json
        with open("futures_symbols.json", "r", encoding="utf-8") as f:
            symbols_config = json.load(f)
        
        # 比较标的列表
        if set(get_symbols()) == set(symbols_config.get("symbols", [])):
            print(f"✓ 标的列表一致: {len(get_symbols())}个标的")
        else:
            print(f"✗ 标的列表不一致: {len(get_symbols())} vs {len(symbols_config.get('symbols', []))}")
        
        # 比较默认标的
        if get_default_symbol() == symbols_config.get("default_symbol"):
            print(f"✓ 默认标的一致: {get_default_symbol()}")
        else:
            print(f"✗ 默认标的不一致: {get_default_symbol()} vs {symbols_config.get('default_symbol')}")
    except Exception as e:
        print(f"✗ 标的列表一致性测试失败: {e}")

if __name__ == "__main__":
    test_config_imports()
    test_config_consistency()
    print("\n配置整合测试完成！")
