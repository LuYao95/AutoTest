# -*- coding: utf-8 -*-
"""
期货标的列表配置模块

此模块定义了可交易的期货标的列表和默认标的，用于下单和获取行情时选择标的。
"""

import os
import json
import logging

# 使用统一日志配置
from src.utils.direct_logger import get_module_logger

# 获取日志记录器
logger = get_module_logger("symbol_list_config")

# 配置文件路径
CONFIG_FILE = "futures_symbols.json"

# 默认标的列表配置
DEFAULT_SYMBOLS_CONFIG = {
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
    ],
    "default_symbol": "GC2512"
}

# 全局变量，保存加载的配置
_symbols_config = None

def load_symbols_config(file_path=CONFIG_FILE):
    """
    加载期货标的配置
    
    参数:
    - file_path: 配置文件路径，默认为futures_symbols.json
    
    返回:
    - 标的配置字典，包含symbols和default_symbol字段
    """
    global _symbols_config
    
    try:
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                logger.info(f"从 {file_path} 加载了 {len(config.get('symbols', []))} 个期货标的")
                _symbols_config = config
                return config
        else:
            logger.warning(f"配置文件 {file_path} 不存在，使用默认配置")
            _symbols_config = DEFAULT_SYMBOLS_CONFIG
            return DEFAULT_SYMBOLS_CONFIG
    except Exception as e:
        logger.error(f"加载期货标的配置失败: {e}")
        _symbols_config = DEFAULT_SYMBOLS_CONFIG
        return DEFAULT_SYMBOLS_CONFIG

def get_symbols_config():
    """
    获取期货标的配置
    
    返回:
    - 标的配置字典，包含symbols和default_symbol字段
    """
    global _symbols_config
    
    if _symbols_config is None:
        return load_symbols_config()
    
    return _symbols_config

def get_symbols():
    """
    获取期货标的列表
    
    返回:
    - 标的列表
    """
    config = get_symbols_config()
    return config.get("symbols", [])

def get_default_symbol():
    """
    获取默认期货标的
    
    返回:
    - 默认标的
    """
    config = get_symbols_config()
    return config.get("default_symbol", "GC2512")

def save_symbols_config(config, file_path=CONFIG_FILE):
    """
    保存期货标的配置
    
    参数:
    - config: 标的配置字典，包含symbols和default_symbol字段
    - file_path: 配置文件路径，默认为futures_symbols.json
    
    返回:
    - 是否保存成功
    """
    global _symbols_config
    
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        _symbols_config = config
        logger.info(f"保存了 {len(config.get('symbols', []))} 个期货标的到 {file_path}")
        return True
    except Exception as e:
        logger.error(f"保存期货标的配置失败: {e}")
        return False

# 初始化时加载配置
load_symbols_config()
