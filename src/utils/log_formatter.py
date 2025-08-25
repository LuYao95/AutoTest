"""
日志格式化模块，提供自定义日志格式化器
"""

import logging
import json
import traceback
from datetime import datetime

class ColoredConsoleFormatter(logging.Formatter):
    """
    彩色控制台日志格式化器
    """
    # 颜色代码
    COLORS = {
        'DEBUG': '\033[94m',  # 蓝色
        'INFO': '\033[92m',   # 绿色
        'WARNING': '\033[93m', # 黄色
        'ERROR': '\033[91m',  # 红色
        'CRITICAL': '\033[41m\033[97m', # 红底白字
        'RESET': '\033[0m'    # 重置
    }
    
    def format(self, record):
        # 使用父类格式化日志记录
        log_message = super().format(record)
        
        # 添加颜色
        if record.levelname in self.COLORS:
            log_message = f"{self.COLORS[record.levelname]}{log_message}{self.COLORS['RESET']}"
        
        return log_message

class DetailedFormatter(logging.Formatter):
    """
    详细日志格式化器，包含更多上下文信息
    """
    def format(self, record):
        # 获取原始格式化信息
        message = super().format(record)
        
        # 添加额外上下文信息
        if hasattr(record, 'request_id'):
            message = f"{message} [RequestID: {record.request_id}]"
        
        if hasattr(record, 'user_id'):
            message = f"{message} [UserID: {record.user_id}]"
        
        if hasattr(record, 'extra_context'):
            message = f"{message} [Context: {record.extra_context}]"
        
        return message

class JsonFormatter(logging.Formatter):
    """
    JSON格式日志格式化器，便于日志聚合和分析
    """
    def format(self, record):
        # 创建日志记录字典
        log_data = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'filename': record.filename,
            'lineno': record.lineno,
            'funcName': record.funcName
        }
        
        # 添加异常信息
        if record.exc_info:
            log_data['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': traceback.format_exception(*record.exc_info)
            }
        
        # 添加额外属性
        for key, value in record.__dict__.items():
            if key.startswith('_') or key in log_data:
                continue
            if isinstance(value, (str, int, float, bool, list, dict, type(None))):
                log_data[key] = value
        
        return json.dumps(log_data, ensure_ascii=False)

# 创建格式化器实例的辅助函数
def create_colored_console_formatter(fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s'):
    """创建彩色控制台格式化器"""
    return ColoredConsoleFormatter(fmt)

def create_detailed_formatter(fmt='%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(funcName)s - %(message)s'):
    """创建详细日志格式化器"""
    return DetailedFormatter(fmt)

def create_json_formatter():
    """创建JSON格式化器"""
    return JsonFormatter()

# 导出函数和类
__all__ = [
    'ColoredConsoleFormatter',
    'DetailedFormatter',
    'JsonFormatter',
    'create_colored_console_formatter',
    'create_detailed_formatter',
    'create_json_formatter'
]