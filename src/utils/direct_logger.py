"""
直接的日志模块，避免循环导入问题
"""

import os
import logging
from logging.handlers import RotatingFileHandler

# 日志目录
LOG_DIR = "runtime_logs"

def setup_logger(name, log_file=None, level=logging.INFO, max_bytes=10*1024*1024, backup_count=5):
    """
    设置日志记录器
    
    参数:
    - name: 日志记录器名称
    - log_file: 日志文件路径，如果为None则不记录到文件
    - level: 日志级别
    - max_bytes: 日志文件最大字节数，超过后自动轮转
    - backup_count: 保留的备份文件数量
    
    返回:
    - 配置好的日志记录器
    """
    # 获取日志记录器
    logger = logging.getLogger(name)
    
    # 如果已经有处理器，说明已经配置过，直接返回
    if logger.handlers:
        return logger
    
    # 设置日志级别
    logger.setLevel(level)
    
    # 创建格式化器
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 如果指定了日志文件，创建文件处理器
    if log_file:
        # 确保日志目录存在
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # 创建文件处理器
        file_handler = RotatingFileHandler(
            log_file,
            mode='a',
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger

# 预定义的日志文件
MODULE_LOG_FILES = {
    "token_manager": f"{LOG_DIR}/utils/token_manager.log",
    "token_storage": f"{LOG_DIR}/utils/token_storage.log",
    "futures_position": f"{LOG_DIR}/api/futures_position.log",
    "futures_order": f"{LOG_DIR}/api/futures_order.log",
    "futures_market_price": f"{LOG_DIR}/api/futures_market.log",
    "futures_trading_advanced": f"{LOG_DIR}/core/futures_trading.log",
    "locust": f"{LOG_DIR}/test/locust.log",
    "main": f"{LOG_DIR}/main.log"
}

# 初始化日志目录
def init_log_directories():
    """初始化日志目录结构"""
    # 创建主日志目录
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)
    
    # 创建子目录
    for log_file in MODULE_LOG_FILES.values():
        log_dir = os.path.dirname(log_file)
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)

# 获取模块日志记录器
def get_module_logger(module_name):
    """
    获取模块的日志记录器
    
    参数:
    - module_name: 模块名称
    
    返回:
    - 配置好的日志记录器
    """
    # 初始化日志目录
    init_log_directories()
    
    # 获取日志文件路径
    log_file = MODULE_LOG_FILES.get(module_name)
    if not log_file:
        log_file = f"{LOG_DIR}/{module_name}.log"
    
    # 设置日志记录器
    return setup_logger(module_name, log_file, level=logging.DEBUG)

# 导出函数
__all__ = ['setup_logger', 'get_module_logger', 'init_log_directories']
