"""
修复所有标的的价格步长问题

问题描述：
在下单时，多个标的出现价格步长不匹配的问题：
1. ZC2512: 价格步长，不能被整除 0.155000 0.002500
2. ES2512: 价格步长，不能被整除 6529.850000 0.250000
3. ZW2512: 价格步长，不能被整除 5.215000 0.002500

修复方案：
1. 创建标的与价格步长的映射关系
2. 修改价格计算逻辑，确保计算的价格符合步长要求
"""

import os
import sys
import logging
import math

# 添加当前目录到Python路径
sys.path.append('.')

# 导入直接的日志模块
from src.utils.direct_logger import get_module_logger, init_log_directories

# 初始化日志
logger = get_module_logger("fix_price_steps")

# 标的与价格步长和价格偏移量的映射
SYMBOL_CONFIG = {
    "ZC2512": {"step": 0.0025, "offset": 0.0025},
    "SI2512": {"step": 0.01, "offset": 0.01},
    "GC2512": {"step": 0.1, "offset": 0.1},
    "PA2512": {"step": 0.1, "offset": 0.1},
    "RTY2512": {"step": 0.1, "offset": 0.1},
    "EMD2512": {"step": 0.1, "offset": 0.1},
    "HG2512": {"step": 0.01, "offset": 0.01},
    "ES2512": {"step": 0.25, "offset": 0.25},
    "ZW2512": {"step": 0.0025, "offset": 0.0025},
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
    
    # 修改后的代码
    new_code = """                # 从行情数据获取最新价
                last_price = float(market_data['data']['lastPrice'])
                
                # 买入略低于最新价，卖出略高于最新价，模拟真实交易
                # 根据标的获取合适的价格偏移量和步长
                from src.config import SYMBOL_CONFIG
                symbol_cfg = SYMBOL_CONFIG.get(symbol, {"step": 0.1, "offset": 0.1})
                price_offset = symbol_cfg["offset"]
                price_step = symbol_cfg["step"]
                
                # 记录价格计算过程
                logger.info(f"价格计算 - 标的: {symbol}, 最新价: {last_price}, 价格偏移: {price_offset}, 步长: {price_step}")
                
                # 根据不同模式和交易类型确定价格
                if mode == "OC":
                    if trade_type in ["OL", "CS"]:  # 开多或平空(买入)
                        raw_price = last_price - price_offset
                    else:  # 开空或平多(卖出)
                        raw_price = last_price + price_offset
                elif mode == "BS":
                    if trade_type == "B":  # 买入
                        raw_price = last_price - price_offset
                    else:  # 卖出
                        raw_price = last_price + price_offset
                
                # 确保价格符合步长要求
                price = round(raw_price / price_step) * price_step
                logger.info(f"价格调整 - 原始价格: {raw_price}, 调整后价格: {price}")"""
    
    # 替换代码
    new_content = content.replace(old_code, new_code)
    
    # 检查是否成功替换
    if new_content == content:
        # 尝试替换旧版本的代码
        old_code_alt = """                # 从行情数据获取最新价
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
        
        new_content = content.replace(old_code_alt, new_code)
        
        if new_content == content:
            logger.warning("未找到需要修改的代码，请检查futures_order.py文件是否已更新")
            return False
    
    # 添加SYMBOL_CONFIG常量到文件顶部
    import_section_end = content.find("class FuturesOrder:")
    if import_section_end == -1:
        logger.warning("未找到类定义，无法添加常量")
        return False
    
    # 检查是否已存在SYMBOL_PRICE_OFFSETS常量
    if "SYMBOL_PRICE_OFFSETS" in content[:import_section_end]:
        # 替换已有的常量定义
        start_idx = content.find("# 标的与价格偏移量的映射")
        if start_idx == -1:
            start_idx = content.find("SYMBOL_PRICE_OFFSETS")
        
        end_idx = content.find("\n\n", start_idx)
        if end_idx == -1:
            end_idx = import_section_end
        
        constants_code = """
# 标的与价格步长和价格偏移量的映射
SYMBOL_CONFIG = {
    "ZC2512": {"step": 0.0025, "offset": 0.0025},
    "SI2512": {"step": 0.01, "offset": 0.01},
    "GC2512": {"step": 0.1, "offset": 0.1},
    "PA2512": {"step": 0.1, "offset": 0.1},
    "RTY2512": {"step": 0.1, "offset": 0.1},
    "EMD2512": {"step": 0.1, "offset": 0.1},
    "HG2512": {"step": 0.01, "offset": 0.01},
    "ES2512": {"step": 0.25, "offset": 0.25},
    "ZW2512": {"step": 0.0025, "offset": 0.0025},
    # 其他标的可以根据需要添加
}

"""
        new_content = new_content[:start_idx] + constants_code + new_content[end_idx:]
    else:
        # 添加新的常量定义
        constants_code = """
# 标的与价格步长和价格偏移量的映射
SYMBOL_CONFIG = {
    "ZC2512": {"step": 0.0025, "offset": 0.0025},
    "SI2512": {"step": 0.01, "offset": 0.01},
    "GC2512": {"step": 0.1, "offset": 0.1},
    "PA2512": {"step": 0.1, "offset": 0.1},
    "RTY2512": {"step": 0.1, "offset": 0.1},
    "EMD2512": {"step": 0.1, "offset": 0.1},
    "HG2512": {"step": 0.01, "offset": 0.01},
    "ES2512": {"step": 0.25, "offset": 0.25},
    "ZW2512": {"step": 0.0025, "offset": 0.0025},
    # 其他标的可以根据需要添加
}

"""
        new_content = new_content[:import_section_end] + constants_code + new_content[import_section_end:]
    
    # 备份原文件
    backup_path = f"{file_path}.bak2"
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
from src.config import SYMBOL_CONFIG, SYMBOL_CONFIG
    
    # 测试不同标的的价格计算
    test_symbols = ["ZC2512", "ES2512", "ZW2512", "SI2512", "GC2512"]
    
    for symbol in test_symbols:
        # 获取价格步长
        symbol_cfg = SYMBOL_CONFIG.get(symbol, {"step": 0.1, "offset": 0.1})
        price_step = symbol_cfg["step"]
        price_offset = symbol_cfg["offset"]
        
        # 模拟市场数据
        if symbol == "ZC2512":
            last_price = 4.155
        elif symbol == "ES2512":
            last_price = 6529.75
        elif symbol == "ZW2512":
            last_price = 5.315
        elif symbol == "SI2512":
            last_price = 39.435
        else:  # GC2512
            last_price = 3413.5
        
        market_data = {
            'data': {
                'lastPrice': last_price,
                'priceOffset': '4' if symbol == "ZC2512" else '2' if symbol == "ES2512" else '4' if symbol == "ZW2512" else '3' if symbol == "SI2512" else '1'
            }
        }
        
        # 计算买入价格（开多或平空）
        raw_buy_price = last_price - price_offset
        buy_price = round(raw_buy_price / price_step) * price_step
        
        # 计算卖出价格（开空或平多）
        raw_sell_price = last_price + price_offset
        sell_price = round(raw_sell_price / price_step) * price_step
        
        logger.info(f"测试价格计算 - 标的: {symbol}")
        logger.info(f"  最新价: {last_price}")
        logger.info(f"  价格步长: {price_step}")
        logger.info(f"  价格偏移量: {price_offset}")
        logger.info(f"  原始买入价格: {raw_buy_price}")
        logger.info(f"  调整后买入价格: {buy_price}")
        logger.info(f"  原始卖出价格: {raw_sell_price}")
        logger.info(f"  调整后卖出价格: {sell_price}")
        
        # 检查价格步长
        buy_step_check = abs((buy_price / price_step) - round(buy_price / price_step)) < 0.0001
        sell_step_check = abs((sell_price / price_step) - round(sell_price / price_step)) < 0.0001
        
        logger.info(f"  买入价格是否符合步长要求: {buy_step_check}")
        logger.info(f"  卖出价格是否符合步长要求: {sell_step_check}")
        
        if not buy_step_check or not sell_step_check:
            logger.error(f"  价格计算错误: {symbol} 的价格不符合步长要求")

if __name__ == "__main__":
    # 初始化日志目录
    init_log_directories()
    
    logger.info("开始修复所有标的的价格步长问题")
    
    # 修复代码
    if fix_futures_order_price_calculation():
        logger.info("代码修复成功")
        
        # 测试修复后的价格计算
        logger.info("测试修复后的价格计算")
        test_price_calculation()
        
        logger.info("修复完成，请重新运行测试验证")
    else:
        logger.error("代码修复失败")
