#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试更新后的导入是否正常工作
"""

import sys
import logging

# 添加当前目录到Python路径
sys.path.append('.')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("test_imports")

def test_config_imports():
    """测试从src.config导入SYMBOL_CONFIG"""
    try:
        from src.config import SYMBOL_CONFIG, get_symbol_config
        logger.info(f"成功从src.config导入SYMBOL_CONFIG")
        logger.info(f"SYMBOL_CONFIG包含 {len(SYMBOL_CONFIG)} 个标的配置")
        
        # 测试辅助函数
        si2512_config = get_symbol_config("SI2512")
        logger.info(f"SI2512配置: step={si2512_config.get('step')}, offset={si2512_config.get('offset')}")
        
        return True
    except Exception as e:
        logger.error(f"从src.config导入SYMBOL_CONFIG失败: {e}")
        return False

def test_futures_order():
    """测试futures_order.py是否正确导入SYMBOL_CONFIG"""
    try:
        import futures_order
        logger.info(f"成功导入futures_order模块")
        
        # 检查futures_order模块是否使用了src.config中的SYMBOL_CONFIG
        from src.config import SYMBOL_CONFIG as config_symbol_config
        symbol_config_id = id(config_symbol_config)
        
        # 获取futures_order模块中的SYMBOL_CONFIG
        futures_order_symbol_config = getattr(futures_order, "SYMBOL_CONFIG", None)
        if futures_order_symbol_config is None:
            logger.error("futures_order模块中没有SYMBOL_CONFIG")
            return False
        
        futures_order_symbol_config_id = id(futures_order_symbol_config)
        
        # 比较两个对象的ID
        if symbol_config_id == futures_order_symbol_config_id:
            logger.info("futures_order模块正确使用了src.config中的SYMBOL_CONFIG")
            return True
        else:
            logger.error("futures_order模块使用了不同的SYMBOL_CONFIG对象")
            return False
    except Exception as e:
        logger.error(f"测试futures_order模块失败: {e}")
        return False

def test_api_order():
    """测试src/api/order.py是否正确导入SYMBOL_CONFIG"""
    try:
        from src.api.order import SYMBOL_CONFIG as api_symbol_config
        logger.info(f"成功从src.api.order导入SYMBOL_CONFIG")
        
        # 检查src.api.order模块是否使用了src.config中的SYMBOL_CONFIG
        from src.config import SYMBOL_CONFIG as config_symbol_config
        
        # 比较两个对象的ID
        if id(api_symbol_config) == id(config_symbol_config):
            logger.info("src.api.order模块正确使用了src.config中的SYMBOL_CONFIG")
            return True
        else:
            logger.error("src.api.order模块使用了不同的SYMBOL_CONFIG对象")
            return False
    except Exception as e:
        logger.error(f"测试src.api.order模块失败: {e}")
        return False

def main():
    """主函数"""
    logger.info("开始测试更新后的导入")
    
    # 测试从src.config导入SYMBOL_CONFIG
    if not test_config_imports():
        logger.error("测试从src.config导入SYMBOL_CONFIG失败")
        return 1
    
    # 测试futures_order.py是否正确导入SYMBOL_CONFIG
    if not test_futures_order():
        logger.error("测试futures_order.py是否正确导入SYMBOL_CONFIG失败")
        return 1
    
    # 测试src/api/order.py是否正确导入SYMBOL_CONFIG
    if not test_api_order():
        logger.error("测试src/api/order.py是否正确导入SYMBOL_CONFIG失败")
        return 1
    
    logger.info("所有测试通过")
    return 0

if __name__ == "__main__":
    sys.exit(main())
