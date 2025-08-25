"""
配置兼容性模块

此模块用于确保配置管理的向后兼容性，避免现有功能受到影响。
"""

import os
import sys
import importlib.util
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("config_compatibility")

def ensure_compatibility():
    """
    确保配置管理的向后兼容性
    """
    # 确保src/config目录存在
    src_config_dir = os.path.join("src", "config")
    if not os.path.exists(src_config_dir):
        os.makedirs(src_config_dir)
        logger.info(f"创建目录: {src_config_dir}")
    
    # 确保src/config/__init__.py存在
    init_py = os.path.join(src_config_dir, "__init__.py")
    if not os.path.exists(init_py):
        with open(init_py, 'w', encoding='utf-8') as f:
            f.write('"""配置模块"""\n')
        logger.info(f"创建文件: {init_py}")
    
    # 确保src/config/futures_test_config.py存在
    futures_test_config_py = os.path.join(src_config_dir, "futures_test_config.py")
    if not os.path.exists(futures_test_config_py):
        # 如果根目录有futures_test_config.py，复制过来
        root_futures_test_config_py = "futures_test_config.py"
        if os.path.exists(root_futures_test_config_py):
            with open(root_futures_test_config_py, 'r', encoding='utf-8') as f:
                content = f.read()
            with open(futures_test_config_py, 'w', encoding='utf-8') as f:
                f.write(content)
            logger.info(f"复制文件: {root_futures_test_config_py} -> {futures_test_config_py}")
        else:
            # 创建默认的futures_test_config.py
            with open(futures_test_config_py, 'w', encoding='utf-8') as f:
                f.write('''"""
期货交易测试配置
"""

# 测试模式常量
TEST_MODE_PERFORMANCE = "performance"  # 性能测试模式
TEST_MODE_FATIGUE = "fatigue"  # 疲劳测试模式

# 默认配置
DEFAULT_CONFIG = {
    "host": "http://192.168.110.190:32035",
    "users": 5,
    "spawn_rate": 1,
    "run_time": "1m",
    "test_mode": TEST_MODE_PERFORMANCE
}

# 测试配置
TEST_CONFIG = {
    TEST_MODE_PERFORMANCE: {
        "wait_time_min": 1,
        "wait_time_max": 1,  # 性能测试模式下，等待1秒后执行一键全平
        "symbols_count_min": 1,
        "symbols_count_max": 3
    },
    TEST_MODE_FATIGUE: {
        "wait_time_min": 10,
        "wait_time_max": 60,  # 疲劳测试模式下，等待10-60秒后执行一键全平
        "symbols_count_min": 1,
        "symbols_count_max": 3
    }
}

# 期货标的配置
SYMBOLS_CONFIG = {
    "default_symbol": "GC2512",
    "symbols": [
        "GC2512",
        "SI2512",
        "CL2512",
        "HG2512",
        "PA2512",
        "ES2512",
        "NQ2512",
        "YM2512",
        "RTY2512",
        "EMD2512",
        "ZC2512",
        "ZW2512",
        "ZS2512",
        "KE2512",
        "ZM2512"
    ]
}
''')
            logger.info(f"创建默认文件: {futures_test_config_py}")
    
    # 确保config_manager.py存在
    config_manager_py = os.path.join(src_config_dir, "config_manager.py")
    if not os.path.exists(config_manager_py):
        logger.error(f"配置管理模块不存在: {config_manager_py}")
        return False
    
    # 确保配置同步
    try:
        # 导入配置管理模块
        spec = importlib.util.spec_from_file_location("config_manager", config_manager_py)
        if spec is None or spec.loader is None:
            logger.error(f"无法加载配置管理模块: {config_manager_py}")
            return False
        
        config_manager = importlib.util.module_from_spec(spec)
        sys.modules["config_manager"] = config_manager
        spec.loader.exec_module(config_manager)
        
        # 同步配置
        if hasattr(config_manager, "sync_configs"):
            config_manager.sync_configs()
            logger.info("配置同步完成")
        else:
            logger.error("配置管理模块缺少sync_configs函数")
            return False
        
        return True
    except Exception as e:
        logger.error(f"确保配置兼容性失败: {e}")
        return False

if __name__ == "__main__":
    if ensure_compatibility():
        print("配置兼容性检查完成，所有配置已同步")
    else:
        print("配置兼容性检查失败，请检查日志")
        sys.exit(1)
