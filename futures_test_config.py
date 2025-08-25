"""
期货交易测试配置
"""

# 测试模式
TEST_MODE_PERFORMANCE = "performance"  # 性能测试模式
TEST_MODE_FATIGUE = "fatigue"          # 疲劳测试模式

# 测试配置
TEST_CONFIG = {
    # 性能测试配置
    TEST_MODE_PERFORMANCE: {
        "wait_time_min": 1,           # 最小等待时间（秒）
        "wait_time_max": 5,           # 最大等待时间（秒）
        "close_delay": 1,             # 下单后等待多少秒执行全平（秒）
        "max_symbols_per_order": 5,   # 每次下单最多标的数量
    },
    
    # 疲劳测试配置
    TEST_MODE_FATIGUE: {
        # 测试用固定持仓时间（5秒）
        "holding_time_distribution": [
            {"time_range": (5, 5),      "weight": 100},  # 固定5秒，方便测试
        ],
        "max_symbols_per_order": 3,   # 每次下单最多标的数量
    }
}

# 默认配置
DEFAULT_CONFIG = {
    "test_mode": TEST_MODE_PERFORMANCE,  # 默认为性能测试模式
    "host": "http://192.168.110.190:32035",
    "users": 10,
    "spawn_rate": 1,
    "run_time": "10m",
}

# 标的配置
SYMBOLS_CONFIG = {
    "default_symbol": "GC2512",
    "symbols": [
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