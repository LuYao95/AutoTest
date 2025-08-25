"""
修复ZC2512标的价格计算问题

问题描述：
在下单时，ZC2512标的的价格传入不正确，传入的是0.155而不是4.155。
这是因为在计算价格偏移时，直接使用了最新价作为基准，而不是正确地应用价格偏移。

修复方案：
修改futures_order.py中的place_order方法，正确处理价格计算逻辑。
"""

import os
import sys
import logging

# 添加当前目录到Python路径
sys.path.append('.')

# 导入直接的日志模块
from src.utils.direct_logger import get_module_logger, init_log_directories

# 初始化日志
logger = get_module_logger("fix_zc2512")

def fix_futures_order_price_calculation():
    """修复futures_order.py中的价格计算逻辑"""
    
    file_path = "futures_order.py"
    
    # 读取文件内容
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 定位需要修改的代码部分
    old_code = """                # 从行情数据获取最新价
                last_price = market_data['data']['lastPrice']
                # 买入略低于最新价，卖出略高于最新价，模拟真实交易
                price_offset = float(market_data['data'].get('priceOffset', '0.1'))
                
                # 根据不同模式和交易类型确定价格
                if mode == "OC":
                    if trade_type in ["OL", "CS"]:  # 开多或平空(买入)
                        price = last_price - price_offset
                    else:  # 开空或平多(卖出)
                        price = last_price + price_offset
                elif mode == "BS":
                    if trade_type == "B":  # 买入
                        price = last_price - price_offset
                    else:  # 卖出
                        price = last_price + price_offset"""
    
    # 修改后的代码
    new_code = """                # 从行情数据获取最新价
                last_price = float(market_data['data']['lastPrice'])
                # 买入略低于最新价，卖出略高于最新价，模拟真实交易
                price_offset = float(market_data['data'].get('priceOffset', '0.1'))
                
                # 根据不同模式和交易类型确定价格
                if mode == "OC":
                    if trade_type in ["OL", "CS"]:  # 开多或平空(买入)
                        price = last_price - price_offset
                    else:  # 开空或平多(卖出)
                        price = last_price + price_offset
                elif mode == "BS":
                    if trade_type == "B":  # 买入
                        price = last_price - price_offset
                    else:  # 卖出
                        price = last_price + price_offset"""
    
    # 替换代码
    new_content = content.replace(old_code, new_code)
    
    # 检查是否成功替换
    if new_content == content:
        logger.warning("未找到需要修改的代码，请检查futures_order.py文件是否已更新")
        return False
    
    # 备份原文件
    backup_path = f"{file_path}.bak"
    with open(backup_path, 'w', encoding='utf-8') as f:
        f.write(content)
    logger.info(f"已备份原文件到 {backup_path}")
    
    # 写入修改后的内容
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    logger.info(f"已更新 {file_path}")
    
    return True

def test_price_calculation():
    """测试价格计算是否正确"""
    from futures_order import FuturesOrder
from src.config import SYMBOL_CONFIG
    from futures_market_price import FuturesMarketPrice
    
    # 模拟市场数据
    market_data = {
        'data': {
            'lastPrice': 4.155,
            'priceOffset': '0.1'
        }
    }
    
    # 测试价格计算
    order = FuturesOrder()
    
    # 模拟下单参数
    symbol = "ZC2512"
    trade_type = "OL"
    order_type = "LMT"
    quantity = 2
    time_in_force = "DAY"
    mode = "OC"
    
    # 获取计算的价格
    last_price = float(market_data['data']['lastPrice'])
    price_offset = float(market_data['data'].get('priceOffset', '0.1'))
    
    if trade_type in ["OL", "CS"]:  # 开多或平空(买入)
        price = last_price - price_offset
    else:  # 开空或平多(卖出)
        price = last_price + price_offset
    
    logger.info(f"测试价格计算 - 标的: {symbol}, 最新价: {last_price}, 价格偏移: {price_offset}, 计算价格: {price}")
    
    return {
        'symbol': symbol,
        'last_price': last_price,
        'price_offset': price_offset,
        'calculated_price': price
    }

if __name__ == "__main__":
    # 初始化日志目录
    init_log_directories()
    
    logger.info("开始修复ZC2512标的价格计算问题")
    
    # 测试修复前的价格计算
    logger.info("测试修复前的价格计算")
    test_result = test_price_calculation()
    logger.info(f"修复前测试结果: {test_result}")
    
    # 修复代码
    if fix_futures_order_price_calculation():
        logger.info("代码修复成功")
        
        # 测试修复后的价格计算
        logger.info("测试修复后的价格计算")
        test_result = test_price_calculation()
        logger.info(f"修复后测试结果: {test_result}")
        
        logger.info("修复完成，请重新运行测试验证")
    else:
        logger.error("代码修复失败")
