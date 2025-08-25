#!/usr/bin/env python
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
