"""
统一日志配置模块
"""

import os
import sys
import logging
import time
import codecs
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from typing import Dict, Any, Optional, List, Union

def setup_logger(name: str, log_file: str = None, level: int = logging.INFO,
                max_bytes: int = 10*1024*1024, backup_count: int = 5) -> logging.Logger:
    """
    设置日志记录器
    
    参数:
    - name: 日志记录器名称
    - log_file: 日志文件路径，如果为None则不记录到文件
    - level: 日志级别
    - max_bytes: 日志文件最大字节数，超过后自动轮转，默认10MB
    - backup_count: 保留的备份文件数量，默认5个
    
    返回:
    - 配置好的日志记录器
    """
    # 获取日志记录器
    logger = get_logger(__name__)
    
    # 如果已经有处理器，说明已经配置过，直接返回
    if logger.handlers:
        return logger
    
    # 设置日志级别
    logger.setLevel(level)
    
    # 创建格式化器 - 添加更多上下文信息
    formatter = logging.Formatter(
        '%(asctime)s [%(process)d:%(thread)d] - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 如果指定了日志文件，创建文件处理器
    if log_file:
        # 确保日志目录存在
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        try:
            # 使用RotatingFileHandler实现按大小轮转
            file_handler = RotatingFileHandler(
                log_file,
                mode='a',
                maxBytes=max_bytes,
                backupCount=backup_count,
                encoding='utf-8',
                delay=False
            )
            file_handler.setLevel(level)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except Exception as e:
            sys.stderr.write(f"警告: 无法创建日志文件处理器 {log_file}: {e}\n")
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger

def setup_daily_logger(name: str, log_file: str = None, level: int = logging.INFO,
                     backup_count: int = 30) -> logging.Logger:
    """
    设置按天轮转的日志记录器
    
    参数:
    - name: 日志记录器名称
    - log_file: 日志文件路径，如果为None则不记录到文件
    - level: 日志级别
    - backup_count: 保留的备份文件数量，默认30天
    
    返回:
    - 配置好的日志记录器
    """
    # 获取日志记录器
    logger = get_logger(__name__)
    
    # 如果已经有处理器，说明已经配置过，直接返回
    if logger.handlers:
        return logger
    
    # 设置日志级别
    logger.setLevel(level)
    
    # 创建格式化器 - 添加更多上下文信息
    formatter = logging.Formatter(
        '%(asctime)s [%(process)d:%(thread)d] - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 如果指定了日志文件，创建文件处理器
    if log_file:
        # 确保日志目录存在
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        try:
            # 使用TimedRotatingFileHandler实现按天轮转
            file_handler = TimedRotatingFileHandler(
                log_file,
                when='midnight',
                interval=1,
                backupCount=backup_count,
                encoding='utf-8',
                delay=False
            )
            file_handler.suffix = "%Y%m%d"  # 设置日志文件后缀格式
            file_handler.setLevel(level)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except Exception as e:
            sys.stderr.write(f"警告: 无法创建日志文件处理器 {log_file}: {e}\n")
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger

def setup_module_loggers(config: Dict[str, Any] = None) -> None:
    """
    设置各模块的日志记录器
    
    参数:
    - config: 日志配置字典，格式为 {模块名: {文件: 文件路径, 级别: 日志级别, 轮转: 轮转类型}}
    """
    # 默认配置
    default_config = {
        "token_manager": {
            "file": "new_logs/token_manager.log", 
            "level": logging.DEBUG,
            "rotation": "size"  # 可选值: "size" 或 "daily"
        },
        "token_storage": {
            "file": "new_logs/token_storage.log", 
            "level": logging.DEBUG,
            "rotation": "size"
        },
        "futures_position": {
            "file": "new_logs/futures_position.log", 
            "level": logging.DEBUG,
            "rotation": "size"
        },
        "futures_order": {
            "file": "new_logs/futures_order.log", 
            "level": logging.DEBUG,
            "rotation": "size"
        },
        "futures_market_price": {
            "file": "new_logs/futures_market.log", 
            "level": logging.DEBUG,
            "rotation": "size"
        },
        "futures_trading_advanced": {
            "file": "new_logs/futures_trading_advanced.log", 
            "level": logging.DEBUG,
            "rotation": "daily"
        }
    }
    
    # 使用提供的配置或默认配置
    config = config or default_config
    
    # 确保日志目录存在
    if not os.path.exists("new_logs"):
        os.makedirs("new_logs")
    
    # 设置各模块的日志记录器
    for module_name, module_config in config.items():
        rotation_type = module_config.get("rotation", "size")
        
        if rotation_type == "daily":
            setup_daily_logger(
                name=module_name,
                log_file=module_config.get("file"),
                level=module_config.get("level", logging.INFO)
            )
        else:  # 默认使用按大小轮转
            setup_logger(
                name=module_name,
                log_file=module_config.get("file"),
                level=module_config.get("level", logging.INFO)
            )

def get_logger(name: str) -> logging.Logger:
    """
    获取日志记录器
    
    参数:
    - name: 日志记录器名称
    
    返回:
    - 日志记录器
    """
    return logging.getLogger(name)

def clear_logs(log_dir: str = "logs", keep_days: int = 7) -> None:
    """
    清理旧的日志文件
    
    参数:
    - log_dir: 日志目录
    - keep_days: 保留最近几天的日志
    """
    if not os.path.exists(log_dir):
        return
    
    current_time = time.time()
    keep_seconds = keep_days * 24 * 60 * 60
    
    for filename in os.listdir(log_dir):
        file_path = os.path.join(log_dir, filename)
        if os.path.isfile(file_path):
            # 检查文件修改时间
            file_mod_time = os.path.getmtime(file_path)
            if current_time - file_mod_time > keep_seconds:
                try:
                    os.remove(file_path)
                    print(f"已删除旧日志文件: {file_path}")
                except Exception as e:
                    print(f"无法删除日志文件 {file_path}: {e}")

# 初始化日志配置
def init_logging(level: int = logging.INFO, clear_old_logs: bool = True) -> None:
    """
    初始化日志配置
    
    参数:
    - level: 根日志记录器的日志级别
    - clear_old_logs: 是否清理旧的日志文件
    """
    # 配置根日志记录器
    logging.basicConfig(
        level=level,
        format='%(asctime)s [%(process)d:%(thread)d] - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=[
            logging.StreamHandler()
        ]
    )
    
    # 清理旧的日志文件
    if clear_old_logs:
        clear_logs()
    
    # 设置各模块的日志记录器
    setup_module_loggers()

# 导出函数
__all__ = [
    'setup_logger', 
    'setup_daily_logger', 
    'setup_module_loggers', 
    'get_logger', 
    'init_logging',
    'clear_logs'
]