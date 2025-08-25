"""
增强的日志模块，支持正常日志和异常日志分离
"""

import os
import logging
from logging.handlers import RotatingFileHandler
import datetime

# 日志目录
LOG_DIR = "runtime_logs"
NORMAL_LOG_DIR = os.path.join(LOG_DIR, "normal")
ERROR_LOG_DIR = os.path.join(LOG_DIR, "error")

class ErrorFilter(logging.Filter):
    """过滤ERROR及以上级别的日志"""
    def filter(self, record):
        return record.levelno < logging.ERROR

class OnlyErrorFilter(logging.Filter):
    """只保留ERROR及以上级别的日志"""
    def filter(self, record):
        return record.levelno >= logging.ERROR

def setup_enhanced_logger(name, level=logging.DEBUG, max_bytes=10*1024*1024, backup_count=5):
    """
    设置增强日志记录器，将正常日志和错误日志分开记录
    
    参数:
    - name: 日志记录器名称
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
    
    # 创建格式化器 - 详细格式，包含上下文信息
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(funcName)s - %(message)s'
    )
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 确保日志目录存在
    if not os.path.exists(NORMAL_LOG_DIR):
        os.makedirs(NORMAL_LOG_DIR)
    if not os.path.exists(ERROR_LOG_DIR):
        os.makedirs(ERROR_LOG_DIR)
    
    # 正常日志文件路径
    normal_log_file = os.path.join(NORMAL_LOG_DIR, f"{name}.log")
    
    # 错误日志文件路径
    error_log_file = os.path.join(ERROR_LOG_DIR, f"{name}_error.log")
    
    # 创建正常日志文件处理器 (INFO及以下)
    normal_file_handler = RotatingFileHandler(
        normal_log_file,
        mode='a',
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    normal_file_handler.setLevel(level)
    normal_file_handler.setFormatter(formatter)
    normal_file_handler.addFilter(ErrorFilter())  # 只记录非错误日志
    logger.addHandler(normal_file_handler)
    
    # 创建错误日志文件处理器 (ERROR及以上)
    error_file_handler = RotatingFileHandler(
        error_log_file,
        mode='a',
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    error_file_handler.setLevel(logging.ERROR)
    error_file_handler.setFormatter(formatter)
    error_file_handler.addFilter(OnlyErrorFilter())  # 只记录错误日志
    logger.addHandler(error_file_handler)
    
    return logger

# 预定义的模块名称
MODULE_NAMES = [
    "token_manager",
    "token_storage",
    "futures_position",
    "futures_order",
    "futures_market_price",
    "futures_trading_advanced",
    "locust",
    "main"
]

# 初始化日志目录
def init_log_directories():
    """初始化日志目录结构"""
    # 创建主日志目录
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)
    
    # 创建正常和错误日志目录
    if not os.path.exists(NORMAL_LOG_DIR):
        os.makedirs(NORMAL_LOG_DIR)
    if not os.path.exists(ERROR_LOG_DIR):
        os.makedirs(ERROR_LOG_DIR)

# 获取模块日志记录器
def get_enhanced_logger(module_name):
    """
    获取模块的增强日志记录器
    
    参数:
    - module_name: 模块名称
    
    返回:
    - 配置好的日志记录器
    """
    # 初始化日志目录
    init_log_directories()
    
    # 设置日志记录器
    return setup_enhanced_logger(module_name, level=logging.DEBUG)

# 记录异常信息的辅助函数
def log_exception(logger, message, exception, include_traceback=True):
    """
    记录异常信息
    
    参数:
    - logger: 日志记录器
    - message: 错误消息
    - exception: 异常对象
    - include_traceback: 是否包含堆栈跟踪
    """
    if include_traceback:
        logger.exception(f"{message}: {str(exception)}")
    else:
        logger.error(f"{message}: {str(exception)}")

# 记录API请求和响应的辅助函数
def log_api_request(logger, method, url, headers=None, data=None, params=None):
    """
    记录API请求信息
    
    参数:
    - logger: 日志记录器
    - method: 请求方法
    - url: 请求URL
    - headers: 请求头
    - data: 请求体
    - params: 查询参数
    """
    logger.info(f"API请求: {method} {url}")
    logger.debug(f"请求头: {headers}")
    if params:
        logger.debug(f"请求参数: {params}")
    if data:
        logger.debug(f"请求体: {data}")

def log_api_response(logger, response, include_body=True):
    """
    记录API响应信息
    
    参数:
    - logger: 日志记录器
    - response: 响应对象
    - include_body: 是否包含响应体
    """
    logger.info(f"API响应: 状态码={response.status_code}")
    logger.debug(f"响应头: {dict(response.headers)}")
    if include_body:
        try:
            body = response.json()
            logger.debug(f"响应体: {body}")
        except:
            logger.debug(f"响应体: {response.text}")

# 导出函数
__all__ = [
    'setup_enhanced_logger', 
    'get_enhanced_logger', 
    'init_log_directories',
    'log_exception',
    'log_api_request',
    'log_api_response'
]
