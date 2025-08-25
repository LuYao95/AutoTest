"""
修正价格计算逻辑

修改下单时的价格计算逻辑：
- 买入操作：获取到的行情价格+1
- 卖出操作：获取到的行情价格-1

这样做的目的是为了确保下单能够成交
"""

import os
import sys
import json
import logging

# 添加当前目录到Python路径
sys.path.append('.')

# 导入日志模块
from src.utils.direct_logger import get_module_logger

# 获取日志记录器
logger = get_module_logger("fix_price_calculation")

def update_price_calculation_logic():
    """
    更新futures_order.py中的价格计算逻辑
    """
    file_path = "futures_order.py"
    
    try:
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 找到需要修改的部分 - 价格计算逻辑
        old_price_calculation = """                # 根据不同模式和交易类型确定价格
                if mode == "OC":
                    if trade_type in ["OL", "CS"]:  # 开多或平空(买入)
                        raw_price = last_price - price_offset + 1  # 加1以确保成交
                    else:  # 开空或平多(卖出)
                        raw_price = last_price + price_offset + 1  # 加1以确保成交
                elif mode == "BS":
                    if trade_type == "B":  # 买入
                        raw_price = last_price - price_offset + 1  # 加1以确保成交
                    else:  # 卖出
                        raw_price = last_price + price_offset + 1  # 加1以确保成交"""
        
        # 新的价格计算逻辑
        new_price_calculation = """                # 根据不同模式和交易类型确定价格
                if mode == "OC":
                    if trade_type in ["OL", "CS"]:  # 开多或平空(买入)
                        raw_price = last_price + 1  # 买入价格 = 行情价格+1
                    else:  # 开空或平多(卖出)
                        raw_price = last_price - 1  # 卖出价格 = 行情价格-1
                elif mode == "BS":
                    if trade_type == "B":  # 买入
                        raw_price = last_price + 1  # 买入价格 = 行情价格+1
                    else:  # 卖出
                        raw_price = last_price - 1  # 卖出价格 = 行情价格-1"""
        
        # 替换价格计算逻辑
        updated_content = content.replace(old_price_calculation, new_price_calculation)
        
        # 检查是否成功替换
        if updated_content == content:
            logger.warning("未找到需要替换的价格计算逻辑，尝试使用更宽松的匹配")
            
            # 尝试更宽松的匹配
            old_price_calculation_pattern = """                # 根据不同模式和交易类型确定价格
                if mode == "OC":
                    if trade_type in ["OL", "CS"]:  # 开多或平空(买入)
                        raw_price = last_price - price_offset"""
            
            new_price_calculation_pattern = """                # 根据不同模式和交易类型确定价格
                if mode == "OC":
                    if trade_type in ["OL", "CS"]:  # 开多或平空(买入)
                        raw_price = last_price + 1  # 买入价格 = 行情价格+1"""
            
            updated_content = content.replace(old_price_calculation_pattern, new_price_calculation_pattern)
            
            # 替换卖出部分
            if updated_content != content:
                old_sell_pattern = """                    else:  # 开空或平多(卖出)
                        raw_price = last_price + price_offset"""
                
                new_sell_pattern = """                    else:  # 开空或平多(卖出)
                        raw_price = last_price - 1  # 卖出价格 = 行情价格-1"""
                
                updated_content = updated_content.replace(old_sell_pattern, new_sell_pattern)
                
                # 替换BS模式买入部分
                old_bs_buy_pattern = """                elif mode == "BS":
                    if trade_type == "B":  # 买入
                        raw_price = last_price - price_offset"""
                
                new_bs_buy_pattern = """                elif mode == "BS":
                    if trade_type == "B":  # 买入
                        raw_price = last_price + 1  # 买入价格 = 行情价格+1"""
                
                updated_content = updated_content.replace(old_bs_buy_pattern, new_bs_buy_pattern)
                
                # 替换BS模式卖出部分
                old_bs_sell_pattern = """                    else:  # 卖出
                        raw_price = last_price + price_offset"""
                
                new_bs_sell_pattern = """                    else:  # 卖出
                        raw_price = last_price - 1  # 卖出价格 = 行情价格-1"""
                
                updated_content = updated_content.replace(old_bs_sell_pattern, new_bs_sell_pattern)
        
        # 检查是否成功替换
        if updated_content == content:
            logger.error("无法找到价格计算逻辑，请手动修改")
            return False
        
        # 写入更新后的内容
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(updated_content)
        
        logger.info("成功更新价格计算逻辑")
        logger.info("买入价格 = 行情价格+1")
        logger.info("卖出价格 = 行情价格-1")
        
        return True
        
    except Exception as e:
        logger.error(f"更新价格计算逻辑失败: {e}")
        return False

if __name__ == "__main__":
    # 如果直接运行此脚本，执行更新
    update_price_calculation_logic()
