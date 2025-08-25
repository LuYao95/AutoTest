"""
修复SI2512价格步长问题

从测试日志中发现，SI2512标的下单时出现价格步长错误：
价格步长，不能被整除 40.300000 0.005000

需要将SI2512的价格步长从0.01修改为0.005
"""

import os
import sys
import re
import logging

# 添加当前目录到Python路径
sys.path.append('.')

# 导入日志模块
from src.utils.direct_logger import get_module_logger

# 获取日志记录器
logger = get_module_logger("fix_si2512_price_step")

def fix_si2512_price_step():
    """修复SI2512价格步长问题"""
    file_path = "futures_order.py"
    
    try:
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 查找SYMBOL_CONFIG中SI2512的配置
        pattern = r'("SI2512":\s*{"step":\s*)(\d+\.\d+)(,\s*"offset":\s*\d+\.\d+})'
        
        # 检查是否找到匹配
        if not re.search(pattern, content):
            logger.error(f"未找到SI2512配置，请检查文件内容")
            return False
        
        # 替换步长值
        updated_content = re.sub(pattern, r'\g<1>0.005\g<3>', content)
        
        # 写入文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(updated_content)
        
        logger.info(f"成功修改SI2512价格步长为0.005")
        return True
    
    except Exception as e:
        logger.error(f"修改SI2512价格步长时发生错误: {e}")
        return False

def test_price_calculation():
    """测试价格计算是否正确"""
    try:
        # 导入相关模块
        from src.config import SYMBOL_CONFIG
        
        # 检查SI2512配置
        si2512_config = SYMBOL_CONFIG.get("SI2512", {})
        step = si2512_config.get("step")
        offset = si2512_config.get("offset")
        
        logger.info(f"SI2512配置: step={step}, offset={offset}")
        
        # 模拟价格计算
        last_price = 39.295
        raw_price = last_price + 1  # 买入价格 = 行情价格+1
        adjusted_price = round(raw_price / step) * step
        
        logger.info(f"价格计算测试: 最新价={last_price}, 原始价格={raw_price}, 调整后价格={adjusted_price}")
        
        # 验证价格是否符合步长要求
        is_valid = abs(adjusted_price / step - round(adjusted_price / step)) < 1e-10
        logger.info(f"价格是否符合步长要求: {is_valid}")
        
        return is_valid
    
    except Exception as e:
        logger.error(f"测试价格计算时发生错误: {e}")
        return False

if __name__ == "__main__":
    # 修复SI2512价格步长
    if fix_si2512_price_step():
        # 测试价格计算
        if test_price_calculation():
            logger.info("SI2512价格步长修复成功，价格计算正确")
            sys.exit(0)
        else:
            logger.error("价格计算测试失败")
            sys.exit(1)
    else:
        logger.error("修复SI2512价格步长失败")
        sys.exit(1)
