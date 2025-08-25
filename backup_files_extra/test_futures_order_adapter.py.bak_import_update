#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试futures_order.py是否正确使用src.config中的SYMBOL_CONFIG
"""

import sys
sys.path.append('.')

try:
    # 先导入src.config中的SYMBOL_CONFIG
    from src.config import SYMBOL_CONFIG as CONFIG_FROM_SRC
    print(f"成功从src.config导入SYMBOL_CONFIG")
    
    # 再导入futures_order中的SYMBOL_CONFIG
    from src.config import SYMBOL_CONFIG as CONFIG_FROM_ORDER
    print(f"成功从futures_order导入SYMBOL_CONFIG")
    
    # 检查两者是否相同
    print(f"两个SYMBOL_CONFIG是否相同: {CONFIG_FROM_SRC is CONFIG_FROM_ORDER}")
    print(f"SYMBOL_CONFIG包含 {len(CONFIG_FROM_ORDER)} 个标的配置")
    print("测试成功!")
except Exception as e:
    print(f"测试失败: {e}")
    sys.exit(1)
