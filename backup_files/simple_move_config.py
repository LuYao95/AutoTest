#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
简单的配置迁移脚本 - 将SYMBOL_CONFIG从futures_order.py移动到src/config/symbol_price_config.py
"""

import os
import shutil
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("simple_move_config")

def main():
    """主函数"""
    try:
        # 1. 恢复futures_order.py（如果之前的脚本已经修改过它）
        if os.path.exists("futures_order.py.bak_config"):
            logger.info("恢复futures_order.py的备份")
            shutil.copy("futures_order.py.bak_config", "futures_order.py")
        
        # 2. 确保src/config目录存在
        os.makedirs("src/config", exist_ok=True)
        
        # 3. 创建symbol_price_config.py（如果不存在）
        config_file = "src/config/symbol_price_config.py"
        if not os.path.exists(config_file):
            logger.info(f"创建{config_file}")
            with open(config_file, 'w', encoding='utf-8') as f:
                f.write('''# -*- coding: utf-8 -*-
"""
标的价格步长配置模块

此模块定义了各个期货标的的价格步长和偏移量配置，用于下单时计算符合交易所要求的价格。
"""

# 标的与价格步长和价格偏移量的映射
SYMBOL_CONFIG = {
    "ZC2512": {"step": 0.0025, "offset": 0.0025},
    "SI2512": {"step": 0.005, "offset": 0.01},
    "GC2512": {"step": 0.1, "offset": 0.1},
    "PA2512": {"step": 0.5, "offset": 0.5},
    "RTY2512": {"step": 0.1, "offset": 0.1},
    "EMD2512": {"step": 0.1, "offset": 0.1},
    "HG2512": {"step": 0.01, "offset": 0.01},
    "ES2512": {"step": 0.25, "offset": 0.25},
    "ZW2512": {"step": 0.0025, "offset": 0.0025},
    "ZM2512": {"step": 0.001, "offset": 0.1},
    "YM2512": {"step": 1.0, "offset": 1.0},
    "CL2512": {"step": 0.01, "offset": 0.1},
    "NQ2512": {"step": 0.25, "offset": 0.25},
    # 其他标的可以根据需要添加
}

def get_symbol_config(symbol, default=None):
    """
    获取指定标的的价格步长和偏移量配置
    
    参数:
    - symbol: 标的代码
    - default: 默认配置，如果未找到指定标的则返回此配置
    
    返回:
    - 标的配置字典，包含step和offset字段
    """
    if default is None:
        default = {"step": 0.01, "offset": 0.1}
    return SYMBOL_CONFIG.get(symbol, default)

def get_price_step(symbol):
    """
    获取指定标的的价格步长
    
    参数:
    - symbol: 标的代码
    
    返回:
    - 价格步长
    """
    return get_symbol_config(symbol)["step"]

def get_price_offset(symbol):
    """
    获取指定标的的价格偏移量
    
    参数:
    - symbol: 标的代码
    
    返回:
    - 价格偏移量
    """
    return get_symbol_config(symbol)["offset"]

def calculate_adjusted_price(symbol, raw_price):
    """
    根据标的的价格步长计算调整后的价格
    
    参数:
    - symbol: 标的代码
    - raw_price: 原始价格
    
    返回:
    - 调整后的价格，符合标的的价格步长要求
    """
    price_step = get_price_step(symbol)
    return round(raw_price / price_step) * price_step
''')
        
        # 4. 更新__init__.py
        init_file = "src/config/__init__.py"
        with open(init_file, 'w', encoding='utf-8') as f:
            f.write('''"""
配置模块

此模块包含项目的各种配置，如环境配置、测试配置、标的配置等。
"""

# 导出配置模块中的函数和常量
try:
    from .env_config import get_current_env, set_current_env, get_api_base_url, get_api_host, get_db_config
except ImportError:
    pass

from .symbol_price_config import SYMBOL_CONFIG, get_symbol_config, get_price_step, get_price_offset, calculate_adjusted_price

# 标记为公共API的函数和常量
__all__ = [
    # 价格步长配置
    "SYMBOL_CONFIG",
    "get_symbol_config",
    "get_price_step",
    "get_price_offset",
    "calculate_adjusted_price"
]''')
        
        # 5. 创建一个测试脚本
        test_file = "test_symbol_config.py"
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write('''#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试从src.config导入SYMBOL_CONFIG
"""

import sys
sys.path.append('.')

try:
    from src.config import SYMBOL_CONFIG, get_symbol_config
    print(f"成功从src.config导入SYMBOL_CONFIG")
    print(f"SYMBOL_CONFIG包含 {len(SYMBOL_CONFIG)} 个标的配置")
    print(f"SI2512配置: {get_symbol_config('SI2512')}")
    print("测试成功!")
except Exception as e:
    print(f"测试失败: {e}")
    sys.exit(1)
''')
        
        logger.info("配置文件已创建，运行测试脚本验证")
        
        return True
    except Exception as e:
        logger.error(f"发生错误: {e}")
        return False

if __name__ == "__main__":
    main()
