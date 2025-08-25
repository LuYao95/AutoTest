"""
自定义测试脚本，可以根据需要自定义测试场景
"""

import os
import sys
import time
import subprocess
import logging
import argparse
from datetime import datetime
from config import RESULTS_DIR

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("custom_test.log"),
        logging.StreamHandler()
    ]
)
# 已由logger_config导入
# logger = logging.getLogger(__name__)

def run_custom_test(host, users, spawn_rate, run_time, test_name="custom"):
    """
    运行自定义测试
    
    参数:
    - host: 目标主机
    - users: 并发用户数
    - spawn_rate: 用户生成速率
    - run_time: 运行时间
    - test_name: 测试名称
    """
    # 创建结果目录
    if not os.path.exists(RESULTS_DIR):
        os.makedirs(RESULTS_DIR)
    
    # 生成时间戳
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 构建结果文件名
    csv_result_prefix = os.path.join(RESULTS_DIR, f"{test_name}_{timestamp}")
    html_result_file = os.path.join(RESULTS_DIR, f"{test_name}_report_{timestamp}.html")
    
    # 构建Locust命令
    cmd = [
        "locust",
        "-f", "locustfile.py",
        "--host", host,
        "--users", str(users),
        "--spawn-rate", str(spawn_rate),
        "--run-time", run_time,
        "--headless",  # 无界面模式
        "--csv", csv_result_prefix,  # CSV结果前缀
        "--html", html_result_file,  # HTML报告
    ]
    
    logger.info(f"启动{test_name}测试")
    logger.info(f"命令: {' '.join(cmd)}")
    
    try:
        # 运行Locust命令
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True
        )
        
        # 实时输出日志
        for line in iter(process.stdout.readline, ''):
            logger.info(line.strip())
            if not line:
                break
        
        # 等待进程完成
        process.wait()
        
        if process.returncode == 0:
            logger.info(f"{test_name}测试完成")
            logger.info(f"结果保存在: {csv_result_prefix}_stats.csv")
            logger.info(f"HTML报告: {html_result_file}")
            return True
        else:
            logger.error(f"{test_name}测试失败，返回码: {process.returncode}")
            return False
            
    except Exception as e:
        logger.error(f"运行测试时发生错误: {str(e)}")
        return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='运行自定义性能测试')
    parser.add_argument('--host', required=True, help='目标主机URL')
    parser.add_argument('--users', type=int, default=10, help='并发用户数')
    parser.add_argument('--spawn-rate', type=int, default=1, help='每秒生成的用户数')
    parser.add_argument('--run-time', default='1m', help='运行时间，格式: 30s, 5m, 1h')
    parser.add_argument('--name', default='custom', help='测试名称')
    
    args = parser.parse_args()
    
    run_custom_test(
        host=args.host,
        users=args.users,
        spawn_rate=args.spawn_rate,
        run_time=args.run_time,
        test_name=args.name
    )
