"""
期货下单API模块

此模块提供期货下单相关的API封装，包括下单、撤单、平仓等功能。
"""

import json
import time
import random
import logging
import requests
from typing import Dict, Any, List, Optional
from datetime import datetime

# 使用统一日志配置
from src.utils.direct_logger import get_module_logger

# 从配置模块导入价格步长配置
from src.config import SYMBOL_CONFIG, get_symbol_config

# 导入原始模块中的类
from futures_order import FuturesOrder

# 获取日志记录器
logger = get_module_logger("futures_order")

# 导出类和配置
__all__ = ["FuturesOrder", "SYMBOL_CONFIG"]