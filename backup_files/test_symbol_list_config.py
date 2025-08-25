#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试标的列表配置

此脚本测试从src.config导入标的列表配置，以及FuturesOrder和FuturesMarketPrice类是否正确使用新的配置。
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
logger = logging.getLogger("test_symbol_list_config")

def test_config_imports():
    """测试从src.config导入标的列表配置"""
    try:
        from src.config import get_symbols_config, get_symbols, get_default_symbol
        
        symbols_config = get_symbols_config()
        symbols = get_symbols()
        default_symbol = get_default_symbol()
        
        logger.info(f"成功从src.config导入标的列表配置")
        logger.info(f"标的列表包含 {len(symbols)} 个标的")
        logger.info(f"默认标的: {default_symbol}")
        
        return True
    except Exception as e:
        logger.error(f"从src.config导入标的列表配置失败: {e}")
        return False

def test_futures_order():
    """测试FuturesOrder类是否正确使用新的配置"""
    try:
        from futures_order import FuturesOrder
        
        order = FuturesOrder()
        
        logger.info(f"成功创建FuturesOrder实例")
        logger.info(f"FuturesOrder.symbols包含 {len(order.symbols)} 个标的")
        logger.info(f"FuturesOrder.default_symbol: {order.default_symbol}")
        
        # 测试从src.config导入的标的列表是否与FuturesOrder实例中的一致
        from src.config import get_symbols, get_default_symbol
        
        config_symbols = get_symbols()
        config_default_symbol = get_default_symbol()
        
        if set(order.symbols) == set(config_symbols) and order.default_symbol == config_default_symbol:
            logger.info("FuturesOrder实例中的标的列表与配置一致")
            return True
        else:
            logger.error("FuturesOrder实例中的标的列表与配置不一致")
            return False
    except Exception as e:
        logger.error(f"测试FuturesOrder失败: {e}")
        return False

def test_futures_market_price():
    """测试FuturesMarketPrice类是否正确使用新的配置"""
    try:
        from futures_market_price import FuturesMarketPrice
        
        market = FuturesMarketPrice()
        
        logger.info(f"成功创建FuturesMarketPrice实例")
        logger.info(f"FuturesMarketPrice.symbols包含 {len(market.symbols)} 个标的")
        logger.info(f"FuturesMarketPrice.default_symbol: {market.default_symbol}")
        
        # 测试从src.config导入的标的列表是否与FuturesMarketPrice实例中的一致
        from src.config import get_symbols, get_default_symbol
        
        config_symbols = get_symbols()
        config_default_symbol = get_default_symbol()
        
        if set(market.symbols) == set(config_symbols) and market.default_symbol == config_default_symbol:
            logger.info("FuturesMarketPrice实例中的标的列表与配置一致")
            return True
        else:
            logger.error("FuturesMarketPrice实例中的标的列表与配置不一致")
            return False
    except Exception as e:
        logger.error(f"测试FuturesMarketPrice失败: {e}")
        return False

def main():
    """主函数"""
    logger.info("开始测试标的列表配置")
    
    # 测试从src.config导入标的列表配置
    if not test_config_imports():
        logger.error("测试从src.config导入标的列表配置失败")
        return 1
    
    # 测试FuturesOrder类是否正确使用新的配置
    if not test_futures_order():
        logger.error("测试FuturesOrder类是否正确使用新的配置失败")
        return 1
    
    # 测试FuturesMarketPrice类是否正确使用新的配置
    if not test_futures_market_price():
        logger.error("测试FuturesMarketPrice类是否正确使用新的配置失败")
        return 1
    
    logger.info("所有测试通过")
    return 0

if __name__ == "__main__":
    sys.exit(main())
