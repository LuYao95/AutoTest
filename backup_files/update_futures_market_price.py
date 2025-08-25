#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
更新FuturesMarketPrice类，使其使用src.config中的标的列表配置
"""

import re
import sys
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("update_futures_market_price")

def update_futures_market_price():
    """更新futures_market_price.py文件，使其使用src.config中的标的列表配置"""
    file_path = "futures_market_price.py"
    
    try:
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 创建备份
        backup_path = f"{file_path}.bak_symbols"
        with open(backup_path, 'w', encoding='utf-8') as f:
            f.write(content)
        logger.info(f"已创建备份: {backup_path}")
        
        # 添加导入语句
        import_pattern = r'from src\.utils\.direct_logger import get_module_logger'
        if re.search(import_pattern, content):
            new_import = 'from src.utils.direct_logger import get_module_logger\n\n# 导入标的列表配置\nfrom src.config import get_symbols, get_default_symbol'
            content = re.sub(import_pattern, new_import, content)
            logger.info("已添加导入语句")
        
        # 修改__init__方法
        init_pattern = r'def __init__\(self, config_file="futures_symbols\.json"\):[^}]*?self\.load_config\(\)'
        if re.search(init_pattern, content, re.DOTALL):
            new_init = '''def __init__(self):
        """
        初始化期货行情价格获取工具
        """
        # 从配置模块获取标的列表
        self.symbols = get_symbols()
        self.default_symbol = get_default_symbol()
        
        if not self.symbols:
            logger.warning("配置中未找到期货标的列表")
        else:
            logger.info(f"成功加载 {len(self.symbols)} 个期货标的")
            logger.info(f"默认期货标的: {self.default_symbol}")'''
            content = re.sub(init_pattern, new_init, content, flags=re.DOTALL)
            logger.info("已更新__init__方法")
        
        # 删除load_config方法
        load_config_pattern = r'def load_config\(self\):[^}]*?logger\.error\(f"加载配置文件失败: \{e\}"\)[^}]*?self\.default_symbol = "GC2512"'
        if re.search(load_config_pattern, content, re.DOTALL):
            content = re.sub(load_config_pattern, '', content, flags=re.DOTALL)
            logger.info("已删除load_config方法")
        
        # 写回文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"已更新 {file_path}")
        return True
    except Exception as e:
        logger.error(f"更新 {file_path} 失败: {e}")
        return False

def main():
    """主函数"""
    logger.info("开始更新FuturesMarketPrice类")
    
    if update_futures_market_price():
        logger.info("更新FuturesMarketPrice类成功")
        return 0
    else:
        logger.error("更新FuturesMarketPrice类失败")
        return 1

if __name__ == "__main__":
    sys.exit(main())
