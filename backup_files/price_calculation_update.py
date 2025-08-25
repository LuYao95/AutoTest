"""
价格计算逻辑更新

将下单时的价格计算逻辑修改为：获取到的价格数据+1后再放到请求体中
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
logger = get_module_logger("price_calculation_update")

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
                        raw_price = last_price - price_offset
                    else:  # 开空或平多(卖出)
                        raw_price = last_price + price_offset
                elif mode == "BS":
                    if trade_type == "B":  # 买入
                        raw_price = last_price - price_offset
                    else:  # 卖出
                        raw_price = last_price + price_offset"""
        
        # 新的价格计算逻辑 - 在原有基础上+1
        new_price_calculation = """                # 根据不同模式和交易类型确定价格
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
        
        # 替换价格计算逻辑
        updated_content = content.replace(old_price_calculation, new_price_calculation)
        
        # 检查是否成功替换
        if updated_content == content:
            logger.error("未找到需要替换的价格计算逻辑代码块")
            return False
        
        # 写入更新后的内容
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(updated_content)
        
        logger.info(f"成功更新{file_path}中的价格计算逻辑")
        
        # 记录修改内容
        logger.info("修改前的价格计算逻辑:")
        logger.info(old_price_calculation)
        logger.info("修改后的价格计算逻辑:")
        logger.info(new_price_calculation)
        
        return True
    
    except Exception as e:
        logger.error(f"更新价格计算逻辑失败: {e}")
        return False

def update_price_calculation_documentation():
    """
    更新价格计算逻辑的文档说明
    """
    file_path = "futures_order.py"
    
    try:
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 找到需要修改的文档注释
        old_comment = """                # 买入略低于最新价，卖出略高于最新价，模拟真实交易"""
        new_comment = """                # 买入略低于最新价+1，卖出略高于最新价+1，确保订单成交"""
        
        # 替换注释
        updated_content = content.replace(old_comment, new_comment)
        
        # 检查是否成功替换
        if updated_content == content:
            logger.warning("未找到需要替换的注释")
            return False
        
        # 写入更新后的内容
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(updated_content)
        
        logger.info(f"成功更新{file_path}中的注释说明")
        return True
    
    except Exception as e:
        logger.error(f"更新注释说明失败: {e}")
        return False

def main():
    """主函数"""
    logger.info("开始更新价格计算逻辑")
    
    # 更新价格计算逻辑
    if update_price_calculation_logic():
        logger.info("价格计算逻辑更新成功")
    else:
        logger.error("价格计算逻辑更新失败")
        return
    
    # 更新文档注释
    if update_price_calculation_documentation():
        logger.info("文档注释更新成功")
    else:
        logger.warning("文档注释更新失败，但不影响功能")
    
    logger.info("价格计算逻辑更新完成")

if __name__ == "__main__":
    main()
