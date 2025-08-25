"""
日志清理模块，用于定期清理过期的日志文件
"""

import os
import time
import logging
from datetime import datetime, timedelta

# 日志目录
LOG_DIR = "runtime_logs"
NORMAL_LOG_DIR = os.path.join(LOG_DIR, "normal")
ERROR_LOG_DIR = os.path.join(LOG_DIR, "error")

# 设置日志
logger = logging.getLogger("log_cleanup")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)

def cleanup_logs(days_to_keep=30, log_dir=LOG_DIR):
    """
    清理指定天数之前的日志文件
    
    参数:
    - days_to_keep: 保留的天数，默认30天
    - log_dir: 日志目录，默认为runtime_logs
    
    返回:
    - 删除的文件数量
    """
    if not os.path.exists(log_dir):
        logger.warning(f"日志目录不存在: {log_dir}")
        return 0
    
    # 计算截止时间
    cutoff_time = time.time() - (days_to_keep * 24 * 60 * 60)
    deleted_count = 0
    
    # 遍历日志目录及其子目录
    for root, dirs, files in os.walk(log_dir):
        for file in files:
            # 只处理.log文件和备份文件(.log.1, .log.2等)
            if file.endswith('.log') or any(file.endswith(f'.log.{i}') for i in range(1, 10)):
                file_path = os.path.join(root, file)
                # 获取文件修改时间
                file_mtime = os.path.getmtime(file_path)
                
                # 如果文件修改时间早于截止时间，删除文件
                if file_mtime < cutoff_time:
                    try:
                        os.remove(file_path)
                        deleted_count += 1
                        logger.info(f"已删除过期日志文件: {file_path}")
                    except Exception as e:
                        logger.error(f"删除日志文件失败: {file_path}, 错误: {e}")
    
    logger.info(f"日志清理完成，共删除 {deleted_count} 个过期日志文件")
    return deleted_count

def cleanup_normal_logs(days_to_keep=30):
    """清理正常日志目录"""
    if os.path.exists(NORMAL_LOG_DIR):
        return cleanup_logs(days_to_keep, NORMAL_LOG_DIR)
    return 0

def cleanup_error_logs(days_to_keep=60):
    """清理错误日志目录，默认保留更长时间"""
    if os.path.exists(ERROR_LOG_DIR):
        return cleanup_logs(days_to_keep, ERROR_LOG_DIR)
    return 0

def run_cleanup(normal_days=30, error_days=60):
    """
    运行日志清理
    
    参数:
    - normal_days: 保留正常日志的天数
    - error_days: 保留错误日志的天数
    """
    logger.info("开始清理日志文件...")
    normal_count = cleanup_normal_logs(normal_days)
    error_count = cleanup_error_logs(error_days)
    logger.info(f"日志清理完成，共删除 {normal_count} 个正常日志文件和 {error_count} 个错误日志文件")

if __name__ == "__main__":
    run_cleanup()