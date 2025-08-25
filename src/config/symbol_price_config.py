# -*- coding: utf-8 -*-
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
