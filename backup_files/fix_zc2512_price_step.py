"""
修复ZC2512标的价格步长问题

问题描述：
在下单时，ZC2512标的的价格传入不正确，传入的是0.155而不是4.155。
这是因为在计算价格偏移时，直接使用了行情数据中的priceOffset字段，
而ZC2512标的的priceOffset值为"4"，导致计算结果为0.155（4.155 - 4.0 = 0.155）。

修复方案：
修改futures_order.py中的place_order方法，正确处理价格偏移量。
"""

import os
import sys
import logging

# 添加当前目录到Python路径
sys.path.append('.')

# 导入直接的日志模块
from src.utils.direct_logger import get_module_logger, init_log_directories

# 初始化日志
logger = get_module_logger("fix_zc2512_price_step")

# 标的与价格偏移量的映射
SYMBOL_PRICE_OFFSETS = {
    "ZC2512": 0.0025,  # 根据价格步长设置
    "SI2512": 0.01,
    "GC2512": 0.1,
    "PA2512": 0.1,
    "RTY2512": 0.1,
    "EMD2512": 0.1,
    "HG2512": 0.01,
    # 其他标的可以根据需要添加
}

def fix_futures_order_price_calculation():
    """修复futures_order.py中的价格计算逻辑"""
    
    file_path = "futures_order.py"
    
    # 读取文件内容
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 定位需要修改的代码部分
    old_code = """                # 从行情数据获取最新价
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
    
    # 修改后的代码
    new_code = """                # 从行情数据获取最新价
                last_price = float(market_data['data']['lastPrice'])
                
                # 买入略低于最新价，卖出略高于最新价，模拟真实交易
                # 根据标的获取合适的价格偏移量
                from src.config import SYMBOL_CONFIG
                price_offset = SYMBOL_PRICE_OFFSETS.get(symbol, 0.1)
                
                # 记录价格计算过程
                logger.info(f"价格计算 - 标的: {symbol}, 最新价: {last_price}, 价格偏移: {price_offset}")
                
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
    
    # 添加SYMBOL_PRICE_OFFSETS常量到文件顶部
    import_section_end = content.find("class FuturesOrder:")
    if import_section_end == -1:
        logger.warning("未找到类定义，无法添加常量")
        return False
    
    constants_code = """
# 标的与价格偏移量的映射
SYMBOL_PRICE_OFFSETS = {
    "ZC2512": 0.0025,  # 根据价格步长设置
    "SI2512": 0.01,
    "GC2512": 0.1,
    "PA2512": 0.1,
    "RTY2512": 0.1,
    "EMD2512": 0.1,
    "HG2512": 0.01,
    # 其他标的可以根据需要添加
}

"""
    
    new_content = new_content[:import_section_end] + constants_code + new_content[import_section_end:]
    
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
from src.config import SYMBOL_CONFIG, SYMBOL_PRICE_OFFSETS
    
    # 测试不同标的的价格计算
    test_symbols = ["ZC2512", "SI2512", "GC2512"]
    
    for symbol in test_symbols:
        # 模拟市场数据
        market_data = {
            'data': {
                'lastPrice': 4.155 if symbol == "ZC2512" else 39.435 if symbol == "SI2512" else 3413.5,
                'priceOffset': '4' if symbol == "ZC2512" else '3' if symbol == "SI2512" else '1'
            }
        }
        
        # 获取价格偏移量
        price_offset = SYMBOL_PRICE_OFFSETS.get(symbol, 0.1)
        
        # 计算价格
        last_price = float(market_data['data']['lastPrice'])
        buy_price = last_price - price_offset
        sell_price = last_price + price_offset
        
        logger.info(f"测试价格计算 - 标的: {symbol}")
        logger.info(f"  最新价: {last_price}")
        logger.info(f"  价格偏移量: {price_offset}")
        logger.info(f"  买入价格: {buy_price}")
        logger.info(f"  卖出价格: {sell_price}")
        
        # 检查价格步长
        if symbol == "ZC2512":
            step = 0.0025
            buy_step_check = (buy_price * 1000) % (step * 1000) < 0.001
            sell_step_check = (sell_price * 1000) % (step * 1000) < 0.001
            logger.info(f"  买入价格是否符合步长要求: {buy_step_check}")
            logger.info(f"  卖出价格是否符合步长要求: {sell_step_check}")

if __name__ == "__main__":
    # 初始化日志目录
    init_log_directories()
    
    logger.info("开始修复ZC2512标的价格步长问题")
    
    # 修复代码
    if fix_futures_order_price_calculation():
        logger.info("代码修复成功")
        
        # 测试修复后的价格计算
        logger.info("测试修复后的价格计算")
        test_price_calculation()
        
        logger.info("修复完成，请重新运行测试验证")
    else:
        logger.error("代码修复失败")
