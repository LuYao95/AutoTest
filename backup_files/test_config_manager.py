"""
测试配置管理模块

此脚本用于测试配置管理模块的功能，确保配置加载正确，向后兼容性良好。
"""

import os
import sys
import json
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("test_config_manager")

# 添加当前目录到Python路径
sys.path.append('.')

def test_config_manager():
    """测试配置管理模块"""
    logger.info("开始测试配置管理模块")
    
    # 测试导入配置管理模块
    try:
        from src.config.config_manager import (
            get_symbols_config,
            get_default_symbol,
            get_all_symbols,
            get_test_config,
            sync_configs
        )
        logger.info("成功导入配置管理模块")
    except ImportError as e:
        logger.error(f"导入配置管理模块失败: {e}")
        return False
    
    # 测试获取标的配置
    try:
        symbols_config = get_symbols_config()
        logger.info(f"标的配置: {symbols_config}")
        
        default_symbol = get_default_symbol()
        logger.info(f"默认标的: {default_symbol}")
        
        all_symbols = get_all_symbols()
        logger.info(f"所有标的: {all_symbols}")
        
        if not symbols_config or not default_symbol or not all_symbols:
            logger.error("获取标的配置失败")
            return False
    except Exception as e:
        logger.error(f"获取标的配置失败: {e}")
        return False
    
    # 测试获取测试配置
    try:
        performance_config = get_test_config("performance")
        logger.info(f"性能测试配置: {performance_config}")
        
        fatigue_config = get_test_config("fatigue")
        logger.info(f"疲劳测试配置: {fatigue_config}")
        
        if not performance_config or not fatigue_config:
            logger.error("获取测试配置失败")
            return False
    except Exception as e:
        logger.error(f"获取测试配置失败: {e}")
        return False
    
    # 测试向后兼容性
    try:
        # 测试从src.config导入
        from src.config import (
            TEST_MODE_PERFORMANCE,
            TEST_MODE_FATIGUE,
            DEFAULT_CONFIG,
            TEST_CONFIG,
            SYMBOLS_CONFIG
        )
        logger.info(f"从src.config导入: TEST_MODE_PERFORMANCE={TEST_MODE_PERFORMANCE}")
        logger.info(f"从src.config导入: SYMBOLS_CONFIG={SYMBOLS_CONFIG}")
        
        # 尝试从根目录导入
        try:
            import futures_test_config
            logger.info(f"从根目录导入: futures_test_config.SYMBOLS_CONFIG={futures_test_config.SYMBOLS_CONFIG}")
        except ImportError:
            logger.warning("无法从根目录导入futures_test_config")
    except ImportError as e:
        logger.error(f"测试向后兼容性失败: {e}")
        return False
    
    # 测试配置同步
    try:
        result = sync_configs()
        logger.info(f"配置同步结果: {result}")
        
        # 检查JSON文件是否存在
        json_path = "futures_symbols.json"
        if os.path.exists(json_path):
            with open(json_path, 'r', encoding='utf-8') as f:
                json_config = json.load(f)
            logger.info(f"JSON配置: {json_config}")
        else:
            logger.warning(f"JSON配置文件不存在: {json_path}")
    except Exception as e:
        logger.error(f"测试配置同步失败: {e}")
        return False
    
    logger.info("配置管理模块测试完成")
    return True

def test_imports():
    """测试导入语句"""
    logger.info("开始测试导入语句")
    
    # 测试从src.config导入
    try:
        from src.config import (
            get_symbols_config,
            get_default_symbol,
            get_all_symbols,
            get_test_config,
            sync_configs,
            TEST_MODE_PERFORMANCE,
            TEST_MODE_FATIGUE,
            DEFAULT_CONFIG,
            TEST_CONFIG,
            SYMBOLS_CONFIG
        )
        logger.info("成功从src.config导入所有符号")
        
        # 测试函数调用
        symbols = get_all_symbols()
        logger.info(f"从src.config导入的函数调用: get_all_symbols()={symbols}")
        
        # 测试常量访问
        logger.info(f"从src.config导入的常量: TEST_MODE_PERFORMANCE={TEST_MODE_PERFORMANCE}")
        logger.info(f"从src.config导入的常量: SYMBOLS_CONFIG={SYMBOLS_CONFIG}")
    except ImportError as e:
        logger.error(f"从src.config导入失败: {e}")
        return False
    
    logger.info("导入语句测试完成")
    return True

if __name__ == "__main__":
    # 运行配置兼容性检查
    try:
        import config_compatibility
        config_compatibility.ensure_compatibility()
    except ImportError:
        logger.warning("无法导入config_compatibility模块")
    
    # 运行测试
    if test_config_manager() and test_imports():
        print("所有测试通过")
    else:
        print("测试失败")
        sys.exit(1)
