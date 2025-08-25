"""
期货交易性能测试启动脚本
"""

import os
import sys
import time
import subprocess
import logging
import argparse
from datetime import datetime

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("futures_test.log"),
        logging.StreamHandler()
    ]
)
# 已由logger_config导入
# logger = logging.getLogger(__name__)

def run_futures_test(host, users, spawn_rate, run_time, test_type="concurrent"):
    """
    运行期货交易性能测试
    
    参数:
    - host: 目标API主机地址
    - users: 并发用户数
    - spawn_rate: 每秒生成的用户数
    - run_time: 运行时间，格式: 30s, 5m, 1h
    - test_type: 测试类型，'concurrent'或'fatigue'
    """
    # 创建结果目录
    results_dir = "results"
    if not os.path.exists(results_dir):
        os.makedirs(results_dir)
    
    # 生成时间戳
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 构建结果文件名
    csv_result_prefix = os.path.join(results_dir, f"futures_{test_type}_{timestamp}")
    html_result_file = os.path.join(results_dir, f"futures_{test_type}_report_{timestamp}.html")
    
    # 构建Locust命令
    cmd = [
        "locust",
        "-f", "futures_trading_test.py",
        "--host", host,
        "--users", str(users),
        "--spawn-rate", str(spawn_rate),
        "--run-time", run_time,
        "--headless",  # 无界面模式
        "--csv", csv_result_prefix,  # CSV结果前缀
        "--html", html_result_file,  # HTML报告
    ]
    
    logger.info(f"启动期货交易{test_type}测试")
    logger.info(f"目标主机: {host}")
    logger.info(f"并发用户数: {users}")
    logger.info(f"用户生成速率: {spawn_rate} 用户/秒")
    logger.info(f"运行时间: {run_time}")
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
            logger.info(f"期货交易{test_type}测试完成")
            logger.info(f"结果保存在: {csv_result_prefix}_stats.csv")
            logger.info(f"HTML报告: {html_result_file}")
            
            # 运行错误分析
            logger.info("开始分析错误数据...")
            analyze_cmd = [
                "python", "error_analyzer.py",
                "--error-file", f"{csv_result_prefix}_failures.csv"
            ]
            subprocess.run(analyze_cmd)
            
            return True
        else:
            logger.error(f"期货交易{test_type}测试失败，返回码: {process.returncode}")
            return False
            
    except Exception as e:
        logger.error(f"运行测试时发生错误: {str(e)}")
        return False

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='运行期货交易性能测试')
    parser.add_argument('--host', required=True, help='目标API主机地址')
    parser.add_argument('--users', type=int, default=50, help='并发用户数')
    parser.add_argument('--spawn-rate', type=int, default=10, help='每秒生成的用户数')
    parser.add_argument('--run-time', default='5m', help='运行时间，格式: 30s, 5m, 1h')
    parser.add_argument('--type', choices=['concurrent', 'fatigue'], default='concurrent', help='测试类型')
    
    args = parser.parse_args()
    
    run_futures_test(
        host=args.host,
        users=args.users,
        spawn_rate=args.spawn_rate,
        run_time=args.run_time,
        test_type=args.type
    )

if __name__ == "__main__":
    main()
