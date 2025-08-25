"""
日志上下文管理模块，用于添加和管理日志上下文信息
"""

import logging
import uuid
import threading
from functools import wraps
from typing import Dict, Any, Optional, Callable

# 线程本地存储，用于存储上下文信息
_thread_local = threading.local()

def init_log_context():
    """初始化当前线程的日志上下文"""
    if not hasattr(_thread_local, 'context'):
        _thread_local.context = {}
    
    # 如果没有请求ID，自动生成一个
    if 'request_id' not in _thread_local.context:
        _thread_local.context['request_id'] = str(uuid.uuid4())

def get_log_context() -> Dict[str, Any]:
    """获取当前线程的日志上下文"""
    init_log_context()
    return _thread_local.context

def set_log_context(key: str, value: Any):
    """设置日志上下文中的值"""
    init_log_context()
    _thread_local.context[key] = value

def clear_log_context():
    """清除当前线程的日志上下文"""
    if hasattr(_thread_local, 'context'):
        _thread_local.context.clear()

def with_log_context(key: str, value: Any):
    """
    装饰器：在函数执行期间添加日志上下文
    
    示例:
    @with_log_context('user_id', '12345')
    def process_user_data():
        logger.info("处理用户数据")  # 日志中会自动包含user_id
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 保存原始上下文中的值
            old_value = None
            if hasattr(_thread_local, 'context') and key in _thread_local.context:
                old_value = _thread_local.context.get(key)
            
            # 设置新值
            set_log_context(key, value)
            
            try:
                # 执行原函数
                return func(*args, **kwargs)
            finally:
                # 恢复原始值或清除
                if old_value is not None:
                    set_log_context(key, old_value)
                elif hasattr(_thread_local, 'context') and key in _thread_local.context:
                    del _thread_local.context[key]
        
        return wrapper
    
    return decorator

class LogContextFilter(logging.Filter):
    """
    日志过滤器，用于将上下文信息添加到日志记录
    """
    def filter(self, record):
        # 将上下文信息添加到日志记录
        context = get_log_context()
        for key, value in context.items():
            setattr(record, key, value)
        
        # 始终允许记录通过
        return True

def setup_log_context_handler(logger: logging.Logger):
    """
    为日志记录器添加上下文过滤器
    
    参数:
    - logger: 要添加上下文过滤器的日志记录器
    """
    # 创建上下文过滤器
    context_filter = LogContextFilter()
    
    # 添加到所有处理器
    for handler in logger.handlers:
        handler.addFilter(context_filter)

def log_with_context(logger: logging.Logger, level: int, msg: str, context: Optional[Dict[str, Any]] = None, **kwargs):
    """
    使用上下文记录日志
    
    参数:
    - logger: 日志记录器
    - level: 日志级别
    - msg: 日志消息
    - context: 临时上下文，不会影响全局上下文
    - **kwargs: 传递给logger的其他参数
    """
    # 如果提供了临时上下文
    if context:
        # 保存原始上下文
        original_context = {}
        for key, value in context.items():
            if hasattr(_thread_local, 'context') and key in _thread_local.context:
                original_context[key] = _thread_local.context.get(key)
            set_log_context(key, value)
        
        try:
            # 记录日志
            logger.log(level, msg, **kwargs)
        finally:
            # 恢复原始上下文
            for key in context:
                if key in original_context:
                    set_log_context(key, original_context[key])
                elif hasattr(_thread_local, 'context') and key in _thread_local.context:
                    del _thread_local.context[key]
    else:
        # 直接记录日志
        logger.log(level, msg, **kwargs)

# 导出函数和类
__all__ = [
    'init_log_context',
    'get_log_context',
    'set_log_context',
    'clear_log_context',
    'with_log_context',
    'LogContextFilter',
    'setup_log_context_handler',
    'log_with_context'
]
