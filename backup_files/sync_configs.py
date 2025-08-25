"""
同步配置文件

此脚本用于同步不同配置文件中的标的列表，确保配置一致性。
"""

import os
import json
import re

# 配置文件路径
ROOT_CONFIG_PY = "futures_test_config.py"
SRC_CONFIG_PY = "src/config/futures_test_config.py"
SYMBOLS_JSON = "futures_symbols.json"

def read_symbols_from_py(file_path):
    """从Python配置文件中读取标的列表"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 使用正则表达式提取标的列表
        match = re.search(r'SYMBOLS_CONFIG\s*=\s*{.*?"symbols"\s*:\s*\[(.*?)\]', content, re.DOTALL)
        if not match:
            print(f"在 {file_path} 中未找到标的列表")
            return None
        
        symbols_str = match.group(1)
        # 提取引号中的标的名称
        symbols = re.findall(r'"([^"]+)"', symbols_str)
        if not symbols:
            symbols = re.findall(r"'([^']+)'", symbols_str)
        
        return symbols
    except Exception as e:
        print(f"读取 {file_path} 失败: {e}")
        return None

def read_symbols_from_json(file_path):
    """从JSON配置文件中读取标的列表"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return config.get('symbols', [])
    except Exception as e:
        print(f"读取 {file_path} 失败: {e}")
        return None

def update_py_config(file_path, symbols, default_symbol=None):
    """更新Python配置文件中的标的列表"""
    try:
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
        
        # 如果指定了默认标的，也更新默认标的
        if default_symbol:
            new_content = re.sub(
                r'("default_symbol"\s*:\s*)"[^"]+"',
                f'\\1"{default_symbol}"',
                new_content
            )
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        print(f"已更新 {file_path}")
        return True
    except Exception as e:
        print(f"更新 {file_path} 失败: {e}")
        return False

def update_json_config(file_path, symbols, default_symbol=None):
    """更新JSON配置文件中的标的列表"""
    try:
        # 读取现有配置
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
        except:
            config = {}
        
        # 更新配置
        config['symbols'] = symbols
        if default_symbol:
            config['default_symbol'] = default_symbol
        
        # 写回文件
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2)
        
        print(f"已更新 {file_path}")
        return True
    except Exception as e:
        print(f"更新 {file_path} 失败: {e}")
        return False

def sync_configs():
    """同步所有配置文件"""
    # 读取所有配置文件中的标的列表
    root_symbols = read_symbols_from_py(ROOT_CONFIG_PY)
    src_symbols = read_symbols_from_py(SRC_CONFIG_PY)
    json_symbols = read_symbols_from_json(SYMBOLS_JSON)
    
    print(f"根目录配置中的标的: {root_symbols}")
    print(f"src/config配置中的标的: {src_symbols}")
    print(f"JSON配置中的标的: {json_symbols}")
    
    # 合并所有标的列表
    all_symbols = set()
    if root_symbols:
        all_symbols.update(root_symbols)
    if src_symbols:
        all_symbols.update(src_symbols)
    if json_symbols:
        all_symbols.update(json_symbols)
    
    # 转换为列表并排序
    all_symbols = sorted(list(all_symbols))
    
    print(f"\n合并后的标的列表: {all_symbols}")
    
    # 确定默认标的
    default_symbol = "GC2512"  # 使用固定的默认标的
    
    # 更新所有配置文件
    if os.path.exists(ROOT_CONFIG_PY):
        update_py_config(ROOT_CONFIG_PY, all_symbols, default_symbol)
    
    if os.path.exists(SRC_CONFIG_PY):
        update_py_config(SRC_CONFIG_PY, all_symbols, default_symbol)
    
    if os.path.exists(SYMBOLS_JSON):
        update_json_config(SYMBOLS_JSON, all_symbols, default_symbol)
    
    print("\n配置同步完成")

if __name__ == "__main__":
    sync_configs()
