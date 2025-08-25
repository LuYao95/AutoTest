"""
统一配置管理模块

此模块提供统一的配置访问接口，解决配置不一致问题，同时保持向后兼容性。
"""

import os
import json
import logging
import importlib
import importlib.util
from typing import Dict, List, Any, Optional

# 获取日志记录器
try:
    from src.utils.direct_logger import get_module_logger
    logger = get_module_logger("config_manager")
except ImportError:
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger("config_manager")

# 配置文件路径
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONFIG_PATHS = {
    "root_config_py": os.path.join(ROOT_DIR, "futures_test_config.py"),
    "src_config_py": os.path.join(ROOT_DIR, "src", "config", "futures_test_config.py"),
    "symbols_json": os.path.join(ROOT_DIR, "futures_symbols.json"),
}

# 默认配置
DEFAULT_SYMBOLS_CONFIG = {
    "default_symbol": "GC2512",
    "symbols": [
        "GC2512", "SI2512", "HG2512", "CL2512", "PA2512", 
        "ES2512", "NQ2512", "YM2512", "RTY2512", "EMD2512", 
        "ZC2512", "ZW2512", "ZS2512", "KE2512", "ZM2512"
    ]
}

DEFAULT_TEST_CONFIG = {
    "performance": {
        "wait_time_min": 1,
        "wait_time_max": 5,
        "symbols_count_min": 1,
        "symbols_count_max": 3
    },
    "fatigue": {
        "wait_time_min": 10,
        "wait_time_max": 60,
        "symbols_count_min": 1,
        "symbols_count_max": 3
    }
}

# 缓存的配置
_cached_symbols_config = None
_cached_test_config = None

def _import_module_from_path(module_path: str) -> Any:
    """从文件路径导入模块"""
    try:
        module_name = os.path.basename(module_path).replace(".py", "")
        spec = importlib.util.spec_from_file_location(module_name, module_path)
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except Exception as e:
        logger.warning(f"导入模块 {module_path} 失败: {e}")
        return None

def _load_symbols_from_py(file_path: str) -> Dict[str, Any]:
    """从Python配置文件加载标的配置"""
    try:
        if not os.path.exists(file_path):
            logger.warning(f"配置文件不存在: {file_path}")
            return None
        
        # 尝试导入模块
        module = _import_module_from_path(file_path)
        if module is None:
            return None
        
        # 获取SYMBOLS_CONFIG
        if hasattr(module, "SYMBOLS_CONFIG"):
            return getattr(module, "SYMBOLS_CONFIG")
        else:
            logger.warning(f"模块 {file_path} 中没有SYMBOLS_CONFIG")
            return None
    except Exception as e:
        logger.warning(f"从 {file_path} 加载标的配置失败: {e}")
        return None

def _load_symbols_from_json(file_path: str) -> Dict[str, Any]:
    """从JSON文件加载标的配置"""
    try:
        if not os.path.exists(file_path):
            logger.warning(f"配置文件不存在: {file_path}")
            return None
        
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"从 {file_path} 加载标的配置失败: {e}")
        return None

def _merge_symbols_configs(configs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """合并多个标的配置"""
    result = {
        "default_symbol": "GC2512",
        "symbols": []
    }
    
    # 合并标的列表
    all_symbols = set()
    for config in configs:
        if config and "symbols" in config:
            all_symbols.update(config["symbols"])
    
    # 设置默认标的
    for config in configs:
        if config and "default_symbol" in config:
            result["default_symbol"] = config["default_symbol"]
            break
    
    # 排序标的列表
    result["symbols"] = sorted(list(all_symbols))
    
    return result

def get_symbols_config() -> Dict[str, Any]:
    """获取标的配置
    
    返回:
        Dict[str, Any]: 包含default_symbol和symbols的字典
    """
    global _cached_symbols_config
    
    # 如果已经缓存，直接返回
    if _cached_symbols_config is not None:
        return _cached_symbols_config
    
    # 从各个配置文件加载
    configs = []
    
    # 从JSON文件加载
    json_config = _load_symbols_from_json(CONFIG_PATHS["symbols_json"])
    if json_config:
        configs.append(json_config)
    
    # 从根目录Python文件加载
    root_config = _load_symbols_from_py(CONFIG_PATHS["root_config_py"])
    if root_config:
        configs.append(root_config)
    
    # 从src/config目录Python文件加载
    src_config = _load_symbols_from_py(CONFIG_PATHS["src_config_py"])
    if src_config:
        configs.append(src_config)
    
    # 如果没有找到任何配置，使用默认配置
    if not configs:
        logger.warning("未找到任何标的配置，使用默认配置")
        _cached_symbols_config = DEFAULT_SYMBOLS_CONFIG
        return DEFAULT_SYMBOLS_CONFIG
    
    # 合并配置
    _cached_symbols_config = _merge_symbols_configs(configs)
    return _cached_symbols_config

def get_default_symbol() -> str:
    """获取默认标的
    
    返回:
        str: 默认标的名称
    """
    config = get_symbols_config()
    return config.get("default_symbol", "GC2512")

def get_all_symbols() -> List[str]:
    """获取所有标的
    
    返回:
        List[str]: 标的列表
    """
    config = get_symbols_config()
    return config.get("symbols", [])

def get_test_config(test_mode: str = "performance") -> Dict[str, Any]:
    """获取测试配置
    
    参数:
        test_mode: 测试模式，"performance"或"fatigue"
    
    返回:
        Dict[str, Any]: 测试配置
    """
    global _cached_test_config
    
    # 如果已经缓存，直接返回
    if _cached_test_config is not None:
        return _cached_test_config.get(test_mode, {})
    
    # 尝试从配置文件加载
    try:
        # 先尝试从src/config目录加载
        try:
            from src.config.futures_test_config import TEST_CONFIG
            _cached_test_config = TEST_CONFIG
            return TEST_CONFIG.get(test_mode, {})
        except ImportError:
            pass
        
        # 再尝试从根目录加载
        try:
            import futures_test_config
            _cached_test_config = futures_test_config.TEST_CONFIG
            return futures_test_config.TEST_CONFIG.get(test_mode, {})
        except ImportError:
            pass
    except Exception as e:
        logger.warning(f"加载测试配置失败: {e}")
    
    # 如果都失败，使用默认配置
    logger.warning("未找到测试配置，使用默认配置")
    _cached_test_config = DEFAULT_TEST_CONFIG
    return DEFAULT_TEST_CONFIG.get(test_mode, {})

def sync_configs() -> bool:
    """同步所有配置文件
    
    将所有配置文件中的标的列表同步为一致
    
    返回:
        bool: 是否同步成功
    """
    try:
        # 获取合并后的标的配置
        config = get_symbols_config()
        
        # 更新JSON文件
        if os.path.exists(CONFIG_PATHS["symbols_json"]):
            with open(CONFIG_PATHS["symbols_json"], 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2)
            logger.info(f"已更新 {CONFIG_PATHS['symbols_json']}")
        
        # 更新根目录Python文件
        if os.path.exists(CONFIG_PATHS["root_config_py"]):
            _update_py_symbols_config(CONFIG_PATHS["root_config_py"], config)
            logger.info(f"已更新 {CONFIG_PATHS['root_config_py']}")
        
        # 更新src/config目录Python文件
        if os.path.exists(CONFIG_PATHS["src_config_py"]):
            _update_py_symbols_config(CONFIG_PATHS["src_config_py"], config)
            logger.info(f"已更新 {CONFIG_PATHS['src_config_py']}")
        
        # 清除缓存
        global _cached_symbols_config
        _cached_symbols_config = None
        
        logger.info("配置同步完成")
        return True
    except Exception as e:
        logger.error(f"同步配置失败: {e}")
        return False

def _update_py_symbols_config(file_path: str, config: Dict[str, Any]) -> bool:
    """更新Python文件中的标的配置"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 格式化标的列表
        symbols = config.get("symbols", [])
        symbols_str = ',\n        '.join([f'"{s}"' for s in symbols])
        symbols_block = f'[\n        {symbols_str}\n    ]'
        
        # 替换标的列表
        import re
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
        
        # 替换默认标的
        default_symbol = config.get("default_symbol", "GC2512")
        new_content = re.sub(
            r'("default_symbol"\s*:\s*)"[^"]+"',
            f'\\1"{default_symbol}"',
            new_content
        )
        
        # 如果还是没有找到匹配，尝试使用单引号
        if new_content == content:
            new_content = re.sub(
                r'(\'default_symbol\'\s*:\s*)\'[^\']+\'',
                f'\\1\'{default_symbol}\'',
                new_content
            )
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        return True
    except Exception as e:
        logger.error(f"更新 {file_path} 失败: {e}")
        return False

# 初始化时自动同步配置
if __name__ == "__main__":
    sync_configs()