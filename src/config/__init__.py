"""
配置模块

此模块包含项目的各种配置，如环境配置、测试配置、标的配置等。
"""

# 导出环境配置
try:
    from .env_config import (
        get_current_env, set_current_env, get_api_base_url, 
        get_api_host, get_db_config, ENV_DEV, ENV_TEST, ENV_PROD,
        API_PATHS, get_api_url, load_env_config, save_env_config
    )
except ImportError:
    pass

# 导出价格步长配置
from .symbol_price_config import (
    SYMBOL_CONFIG, get_symbol_config, get_price_step, 
    get_price_offset, calculate_adjusted_price
)

# 导出标的列表配置
from .symbol_list_config import (
    get_symbols_config, get_symbols, get_default_symbol, 
    save_symbols_config, DEFAULT_SYMBOLS_CONFIG
)

# 导出测试配置
from .futures_test_config import (
    TEST_MODE_PERFORMANCE, TEST_MODE_FATIGUE,
    DEFAULT_CONFIG, TEST_CONFIG, SYMBOLS_CONFIG, load_symbols_config
)

# 标记为公共API的函数和常量
__all__ = [
    # 环境配置
    "get_current_env",
    "set_current_env",
    "get_api_base_url",
    "get_api_host",
    "get_db_config",
    "ENV_DEV",
    "ENV_TEST",
    "ENV_PROD",
    "API_PATHS",
    "get_api_url",
    "load_env_config",
    "save_env_config",
    
    # 价格步长配置
    "SYMBOL_CONFIG",
    "get_symbol_config",
    "get_price_step",
    "get_price_offset",
    "calculate_adjusted_price",
    
    # 标的列表配置
    "get_symbols_config",
    "get_symbols",
    "get_default_symbol",
    "save_symbols_config",
    "DEFAULT_SYMBOLS_CONFIG",
    
    # 测试配置
    "TEST_MODE_PERFORMANCE",
    "TEST_MODE_FATIGUE",
    "DEFAULT_CONFIG",
    "TEST_CONFIG",
    "SYMBOLS_CONFIG",
    "load_symbols_config"
]