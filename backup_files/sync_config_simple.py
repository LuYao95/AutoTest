"""
同步配置文件（简化版）

此脚本用于同步不同配置文件中的标的列表，确保配置一致性。
采用简化的方案，不依赖于复杂的模块导入。
"""

import os
import json
import re
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("sync_config")

# 配置文件路径
ROOT_CONFIG_PY = "futures_test_config.py"
SRC_CONFIG_PY = "src/config/futures_test_config.py"
SYMBOLS_JSON = "futures_symbols.json"

def read_symbols_from_py(file_path):
    """从Python配置文件中读取标的列表"""
    try:
        if not os.path.exists(file_path):
            logger.warning(f"文件不存在: {file_path}")
            return None
            
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 使用正则表达式提取标的列表
        match = re.search(r'SYMBOLS_CONFIG\s*=\s*{.*?"symbols"\s*:\s*\[(.*?)\]', content, re.DOTALL)
        if not match:
            logger.warning(f"在 {file_path} 中未找到标的列表")
            return None
        
        symbols_str = match.group(1)
        # 提取引号中的标的名称
        symbols = re.findall(r'"([^"]+)"', symbols_str)
        if not symbols:
            symbols = re.findall(r"'([^']+)'", symbols_str)
        
        # 提取默认标的
        default_match = re.search(r'"default_symbol"\s*:\s*"([^"]+)"', content)
        if not default_match:
            default_match = re.search(r"'default_symbol'\s*:\s*'([^']+)'", content)
        
        default_symbol = default_match.group(1) if default_match else "GC2512"
        
        return {
            "default_symbol": default_symbol,
            "symbols": symbols
        }
    except Exception as e:
        logger.error(f"读取 {file_path} 失败: {e}")
        return None

def read_symbols_from_json(file_path):
    """从JSON配置文件中读取标的列表"""
    try:
        if not os.path.exists(file_path):
            logger.warning(f"文件不存在: {file_path}")
            return None
            
        with open(file_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return config
    except Exception as e:
        logger.error(f"读取 {file_path} 失败: {e}")
        return None

def update_py_config(file_path, symbols, default_symbol=None):
    """更新Python配置文件中的标的列表"""
    try:
        if not os.path.exists(file_path):
            logger.warning(f"文件不存在: {file_path}")
            return False
            
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 格式化标的列表
        symbols_str = ',\n        '.join([f'"{s}"' for s in symbols])
        symbols_block = f'[\n        {symbols_str}\n    ]'
        
        # 替换标的列表
        new_content = re.sub(
            r'(SYMBOLS_CONFIG\s*=\s*{\s*"default_symbol"\s*:\s*"[^"]+"\s*,\s*"symbols"\s*:\s*)\[.*?\]',
            f'\\1{symbols_block}',
            content,
            flags=re.DOTALL
        )
        
        # 如果没有找到匹配，可能是格式不同，尝试另一种替换方式
        if new_content == content:
            new_content = re.sub(
                r'(SYMBOLS_CONFIG\s*=\s*{\s*\'default_symbol\'\s*:\s*\'[^\']+\'\s*,\s*\'symbols\'\s*:\s*)\[.*?\]',
                f'\\1{symbols_block}',
                content,
                flags=re.DOTALL
            )
        
        # 如果指定了默认标的，也更新默认标的
        if default_symbol:
            new_content = re.sub(
                r'("default_symbol"\s*:\s*)"[^"]+"',
                f'\\1"{default_symbol}"',
                new_content
            )
            
            # 如果没有找到匹配，尝试使用单引号
            if new_content == content or not re.search(r'"default_symbol"\s*:\s*"[^"]+"', content):
                new_content = re.sub(
                    r'(\'default_symbol\'\s*:\s*)\'[^\']+\'',
                    f'\\1\'{default_symbol}\'',
                    new_content
                )
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        logger.info(f"已更新 {file_path}")
        return True
    except Exception as e:
        logger.error(f"更新 {file_path} 失败: {e}")
        return False

def update_json_config(file_path, symbols, default_symbol=None):
    """更新JSON配置文件中的标的列表"""
    try:
        # 读取现有配置
        config = {}
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
            except:
                pass
        
        # 更新配置
        config['symbols'] = symbols
        if default_symbol:
            config['default_symbol'] = default_symbol
        
        # 写回文件
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2)
        
        logger.info(f"已更新 {file_path}")
        return True
    except Exception as e:
        logger.error(f"更新 {file_path} 失败: {e}")
        return False

def sync_configs():
    """同步所有配置文件"""
    # 读取所有配置文件中的标的列表
    root_config = read_symbols_from_py(ROOT_CONFIG_PY)
    src_config = read_symbols_from_py(SRC_CONFIG_PY)
    json_config = read_symbols_from_json(SYMBOLS_JSON)
    
    logger.info(f"根目录配置中的标的: {root_config}")
    logger.info(f"src/config配置中的标的: {src_config}")
    logger.info(f"JSON配置中的标的: {json_config}")
    
    # 合并所有标的列表
    all_symbols = set()
    default_symbol = "GC2512"
    
    if root_config:
        all_symbols.update(root_config.get("symbols", []))
        default_symbol = root_config.get("default_symbol", default_symbol)
    
    if src_config:
        all_symbols.update(src_config.get("symbols", []))
        if not root_config:  # 如果根目录配置不存在，使用src/config配置的默认标的
            default_symbol = src_config.get("default_symbol", default_symbol)
    
    if json_config:
        all_symbols.update(json_config.get("symbols", []))
        if not root_config and not src_config:  # 如果其他配置都不存在，使用JSON配置的默认标的
            default_symbol = json_config.get("default_symbol", default_symbol)
    
    # 转换为列表并排序
    all_symbols = sorted(list(all_symbols))
    
    logger.info(f"\n合并后的标的列表: {all_symbols}")
    logger.info(f"默认标的: {default_symbol}")
    
    # 更新所有配置文件
    if os.path.exists(ROOT_CONFIG_PY):
        update_py_config(ROOT_CONFIG_PY, all_symbols, default_symbol)
    
    if os.path.exists(SRC_CONFIG_PY):
        update_py_config(SRC_CONFIG_PY, all_symbols, default_symbol)
    
    update_json_config(SYMBOLS_JSON, all_symbols, default_symbol)
    
    logger.info("\n配置同步完成")

if __name__ == "__main__":
    sync_configs()
