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
        "immediate_close": True,      # 是否立即全平
        "max_symbols_per_order": 5,   # 每次下单最多标的数量
    },
    
    # 疲劳测试配置
    TEST_MODE_FATIGUE: {
        # 持仓时间分布（权重总和应为100）
        "holding_time_distribution": [
            {"time_range": (60, 300),      "weight": 40},  # 1-5分钟，40%概率
            {"time_range": (300, 1800),    "weight": 30},  # 5-30分钟，30%概率
            {"time_range": (1800, 3600),   "weight": 20},  # 30分钟-1小时，20%概率
            {"time_range": (3600, 10800),  "weight": 10},  # 1-3小时，10%概率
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
        "GC2512",
        "SI2512",
        "CL2512",
        "HG2512",
        "PA2512",
        "ES2512",
        "NQ2512",
        "YM2512",
        "RTY2512",
        "EMD2512",
        "ZC2512",
        "ZW2512",
        "ZS2512",
        "KE2512",
        "ZM2512"
    ]
}