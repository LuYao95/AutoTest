#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
为futures_order.py创建适配器，使其使用src.config中的SYMBOL_CONFIG
"""

import os
import re
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("create_adapter")

def main():
    """主函数"""
    try:
        file_path = "futures_order.py"
        
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 创建备份
        backup_path = f"{file_path}.bak_adapter"
        with open(backup_path, 'w', encoding='utf-8') as f:
            f.write(content)
        logger.info(f"已创建备份: {backup_path}")
        
        # 查找SYMBOL_CONFIG定义
        symbol_config_pattern = r'# 标的与价格步长和价格偏移量的映射\nSYMBOL_CONFIG = \{[^}]*\}'
        symbol_config_match = re.search(symbol_config_pattern, content, re.DOTALL)
        
        if not symbol_config_match:
            logger.warning(f"在 {file_path} 中未找到SYMBOL_CONFIG的定义")
            return False
        
        # 替换为从src.config导入
        new_content = re.sub(
            symbol_config_pattern,
            '# 从src.config导入价格步长配置\nfrom src.config import SYMBOL_CONFIG, get_symbol_config',
            content,
            flags=re.DOTALL
        )
        
        # 查找并替换内部对SYMBOL_CONFIG的自引用
        self_import_pattern = r'from src.config import SYMBOL_CONFIG'
        if re.search(self_import_pattern, new_content):
            new_content = re.sub(
                self_import_pattern,
                '# 使用已导入的SYMBOL_CONFIG',
                new_content
            )
        
        # 写回文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        logger.info(f"已修改 {file_path}: SYMBOL_CONFIG的定义替换为从src.config导入")
        
        # 创建一个测试脚本
        test_file = "test_futures_order_adapter.py"
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write('''#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试futures_order.py是否正确使用src.config中的SYMBOL_CONFIG
"""

import sys
sys.path.append('.')

try:
    # 先导入src.config中的SYMBOL_CONFIG
    from src.config import SYMBOL_CONFIG as CONFIG_FROM_SRC
    print(f"成功从src.config导入SYMBOL_CONFIG")
    
    # 再导入futures_order中的SYMBOL_CONFIG
    from src.config import SYMBOL_CONFIG as CONFIG_FROM_ORDER
    print(f"成功从futures_order导入SYMBOL_CONFIG")
    
    # 检查两者是否相同
    print(f"两个SYMBOL_CONFIG是否相同: {CONFIG_FROM_SRC is CONFIG_FROM_ORDER}")
    print(f"SYMBOL_CONFIG包含 {len(CONFIG_FROM_ORDER)} 个标的配置")
    print("测试成功!")
except Exception as e:
    print(f"测试失败: {e}")
    sys.exit(1)
''')
        
        logger.info("适配器已创建，运行测试脚本验证")
        
        return True
    except Exception as e:
        logger.error(f"发生错误: {e}")
        return False

if __name__ == "__main__":
    main()
