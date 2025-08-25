# -*- coding: utf-8 -*-
"""期货交易测试配置"""


import os
import json

# 测试模式常量
TEST_MODE_PERFORMANCE = 'performance'  # 性能测试模式
TEST_MODE_FATIGUE = 'fatigue'  # 疲劳测试模式

# 默认配置
DEFAULT_CONFIG = {
    'host': 'http://192.168.110.190:32035',
    'users': 5,
    'spawn_rate': 1,
    'run_time': '1m',
    'test_mode': TEST_MODE_PERFORMANCE
}

# 测试配置
TEST_CONFIG = {
    TEST_MODE_PERFORMANCE: {
        'wait_time_min': 1,
        'wait_time_max': 1,  # 性能测试模式下，等待1秒后执行一键全平
        'symbols_count_min': 1,
        'symbols_count_max': 3
    },
    TEST_MODE_FATIGUE: {
        'wait_time_min': 10,
        'wait_time_max': 60,  # 疲劳测试模式下，等待10-60秒后执行一键全平
        'symbols_count_min': 1,
        'symbols_count_max': 3
    }
}

# 期货标的配置
SYMBOLS_CONFIG = {
    'default_symbol': 'GC2512',
    'symbols': [
        "CL2512",
        "EMD2512",
        "ES2512",
        "GC2512",
        "HG2512",
        "KE2512",
        "MGBP2509",
        "NK2509",
        "NQ2512",
        "PA2512",
        "RTY2512",
        "SI2512",
        "VIX2512",
        "YM2512",
        "ZC2512",
        "ZF2509",
        "ZM2512",
        "ZS2512",
        "ZW2512"
    ]
}

def load_symbols_config(file_path='futures_symbols.json'):
    '''加载期货标的配置'''
    try:
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                return config
        else:
            return SYMBOLS_CONFIG
    except Exception as e:
        print(f'加载期货标的配置失败: {e}')
        return SYMBOLS_CONFIG
