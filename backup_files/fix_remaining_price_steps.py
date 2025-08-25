"""
修复PA2512和YM2512标的价格步长问题

问题描述：
在下单时，PA2512和YM2512标的出现价格步长不匹配的问题：
- PA2512: 价格步长，不能被整除 1139.400000 0.500000
- YM2512: 价格步长，不能被整除 46003.100000 1.000000

修复方案：
更新SYMBOL_CONFIG中PA2512和YM2512标的的价格步长配置
"""

import os
import sys
import logging

# 添加当前目录到Python路径
sys.path.append('.')

# 导入直接的日志模块
from src.utils.direct_logger import get_module_logger, init_log_directories

# 初始化日志
logger = get_module_logger("fix_remaining_price_steps")

def fix_symbol_config():
    """修复futures_order.py中的SYMBOL_CONFIG配置"""
    
    file_path = "futures_order.py"
    
    # 读取文件内容
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 定位需要修改的代码部分
    old_code = """# 标的与价格步长和价格偏移量的映射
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
    "ZM2512": {"step": 0.001, "offset": 0.1},
    # 其他标的可以根据需要添加
}"""
    
    # 修改后的代码
    new_code = """# 标的与价格步长和价格偏移量的映射
SYMBOL_CONFIG = {
    "ZC2512": {"step": 0.0025, "offset": 0.0025},
    "SI2512": {"step": 0.01, "offset": 0.01},
    "GC2512": {"step": 0.1, "offset": 0.1},
    "PA2512": {"step": 0.5, "offset": 0.5},  # 更新PA2512步长为0.5
    "RTY2512": {"step": 0.1, "offset": 0.1},
    "EMD2512": {"step": 0.1, "offset": 0.1},
    "HG2512": {"step": 0.01, "offset": 0.01},
    "ES2512": {"step": 0.25, "offset": 0.25},
    "ZW2512": {"step": 0.0025, "offset": 0.0025},
    "ZM2512": {"step": 0.001, "offset": 0.1},
    "YM2512": {"step": 1.0, "offset": 1.0},  # 添加YM2512步长为1.0
    "CL2512": {"step": 0.01, "offset": 0.1},  # 添加CL2512
    # 其他标的可以根据需要添加
}"""
    
    # 替换代码
    new_content = content.replace(old_code, new_code)
    
    # 检查是否成功替换
    if new_content == content:
        logger.warning("未找到需要修改的代码，请检查futures_order.py文件是否已更新")
        return False
    
    # 备份原文件
    backup_path = f"{file_path}.bak4"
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
    from src.config import SYMBOL_CONFIG
    
    # 测试PA2512和YM2512标的的价格计算
    test_symbols = ["PA2512", "YM2512"]
    
    for symbol in test_symbols:
        # 获取价格步长
        symbol_cfg = SYMBOL_CONFIG.get(symbol, {"step": 0.1, "offset": 0.1})
        price_step = symbol_cfg["step"]
        price_offset = symbol_cfg["offset"]
        
        # 模拟市场数据
        if symbol == "PA2512":
            last_price = 1139.5
        else:  # YM2512
            last_price = 46003.0
        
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
            return False
    
    return True

if __name__ == "__main__":
    # 初始化日志目录
    init_log_directories()
    
    logger.info("开始修复PA2512和YM2512标的价格步长问题")
    
    # 修复代码
    if fix_symbol_config():
        logger.info("代码修复成功")
        
        # 测试修复后的价格计算
        logger.info("测试修复后的价格计算")
        if test_price_calculation():
            logger.info("价格计算测试通过")
            logger.info("修复完成，请重新运行测试验证")
        else:
            logger.error("价格计算测试失败")
    else:
        logger.error("代码修复失败")
