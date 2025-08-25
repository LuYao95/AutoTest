"""
期货交易性能测试启动脚本（优化版）
"""

import os
import sys
import time
import subprocess
import logging
import argparse
import json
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

def run_futures_test(host, users, spawn_rate, run_time, test_type="concurrent", locustfile="futures_trading_test_optimized.py"):
    """
    运行期货交易性能测试
    
    参数:
    - host: 目标API主机地址
    - users: 并发用户数
    - spawn_rate: 每秒生成的用户数
    - run_time: 运行时间，格式: 30s, 5m, 1h
    - test_type: 测试类型，'concurrent'或'fatigue'
    - locustfile: 使用的Locust文件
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
    log_file = os.path.join(results_dir, f"futures_{test_type}_log_{timestamp}.log")
    
    # 构建Locust命令
    cmd = [
        "locust",
        "-f", locustfile,
        "--host", host,
        "--users", str(users),
        "--spawn-rate", str(spawn_rate),
        "--run-time", run_time,
        "--headless",  # 无界面模式
        "--csv", csv_result_prefix,  # CSV结果前缀
        "--html", html_result_file,  # HTML报告
        "--logfile", log_file,  # 日志文件
        "--loglevel", "INFO"  # 日志级别
    ]
    
    logger.info(f"启动期货交易{test_type}测试")
    logger.info(f"目标主机: {host}")
    logger.info(f"并发用户数: {users}")
    logger.info(f"用户生成速率: {spawn_rate} 用户/秒")
    logger.info(f"运行时间: {run_time}")
    logger.info(f"测试脚本: {locustfile}")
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
            logger.info(f"详细日志: {log_file}")
            
            # 运行错误分析
            logger.info("开始分析错误数据...")
            analyze_cmd = [
                "python", "error_analyzer.py",
                "--error-file", f"{csv_result_prefix}_failures.csv"
            ]
            subprocess.run(analyze_cmd)
            
            # 生成测试摘要
            generate_summary(csv_result_prefix, html_result_file, log_file, test_type, host, users, spawn_rate, run_time)
            
            return True
        else:
            logger.error(f"期货交易{test_type}测试失败，返回码: {process.returncode}")
            return False
            
    except Exception as e:
        logger.error(f"运行测试时发生错误: {str(e)}")
        return False

def generate_summary(csv_prefix, html_report, log_file, test_type, host, users, spawn_rate, run_time):
    """生成测试摘要"""
    try:
        # 读取统计数据
        stats_file = f"{csv_prefix}_stats.csv"
        if os.path.exists(stats_file):
            import pandas as pd
            stats_df = pd.read_csv(stats_file)
            
            # 读取错误数据
            failures_file = f"{csv_prefix}_failures.csv"
            has_failures = os.path.exists(failures_file)
            failures_df = pd.read_csv(failures_file) if has_failures else None
            
            # 生成摘要文件
            summary_file = f"{csv_prefix}_summary.txt"
            with open(summary_file, 'w', encoding='utf-8') as f:
                f.write("# 期货交易性能测试摘要\n\n")
                f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                
                f.write("## 测试配置\n\n")
                f.write(f"- 测试类型: {test_type}\n")
                f.write(f"- 目标主机: {host}\n")
                f.write(f"- 并发用户数: {users}\n")
                f.write(f"- 用户生成速率: {spawn_rate} 用户/秒\n")
                f.write(f"- 运行时间: {run_time}\n\n")
                
                f.write("## 测试结果\n\n")
                f.write(f"- 总请求数: {stats_df['Total'].sum()}\n")
                f.write(f"- 失败请求数: {stats_df['Fails'].sum()}\n")
                f.write(f"- 失败率: {stats_df['Fails'].sum() / stats_df['Total'].sum() * 100:.2f}%\n")
                f.write(f"- 平均响应时间: {stats_df['Average Response Time'].mean():.2f} ms\n")
                f.write(f"- 中位数响应时间: {stats_df['Median Response Time'].mean():.2f} ms\n")
                f.write(f"- 90%响应时间: {stats_df['90%'].mean():.2f} ms\n")
                f.write(f"- 最大响应时间: {stats_df['Max Response Time'].max():.2f} ms\n")
                f.write(f"- 请求速率: {stats_df['Requests/s'].mean():.2f} 请求/秒\n\n")
                
                # 按请求类型统计
                f.write("## 请求类型统计\n\n")
                for name, group in stats_df.groupby('Name'):
                    f.write(f"### {name}\n")
                    f.write(f"- 总请求数: {group['Total'].sum()}\n")
                    f.write(f"- 失败请求数: {group['Fails'].sum()}\n")
                    f.write(f"- 失败率: {group['Fails'].sum() / group['Total'].sum() * 100:.2f}%\n")
                    f.write(f"- 平均响应时间: {group['Average Response Time'].mean():.2f} ms\n")
                    f.write(f"- 请求速率: {group['Requests/s'].mean():.2f} 请求/秒\n\n")
                
                # 错误统计
                if has_failures and not failures_df.empty:
                    f.write("## 错误统计\n\n")
                    error_counts = failures_df['Error'].value_counts()
                    for error, count in error_counts.items():
                        f.write(f"- {error}: {count} 次\n")
                    f.write("\n")
                
                f.write("## 结果文件\n\n")
                f.write(f"- 统计数据: {os.path.basename(stats_file)}\n")
                f.write(f"- HTML报告: {os.path.basename(html_report)}\n")
                f.write(f"- 详细日志: {os.path.basename(log_file)}\n")
                if has_failures:
                    f.write(f"- 错误数据: {os.path.basename(failures_file)}\n")
            
            logger.info(f"测试摘要已生成: {summary_file}")
            
    except Exception as e:
        logger.error(f"生成测试摘要时发生错误: {str(e)}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='运行期货交易性能测试')
    parser.add_argument('--host', required=True, help='目标API主机地址')
    parser.add_argument('--users', type=int, default=50, help='并发用户数')
    parser.add_argument('--spawn-rate', type=int, default=10, help='每秒生成的用户数')
    parser.add_argument('--run-time', default='5m', help='运行时间，格式: 30s, 5m, 1h')
    parser.add_argument('--type', choices=['concurrent', 'fatigue'], default='concurrent', help='测试类型')
    parser.add_argument('--script', default='futures_trading_test_optimized.py', help='使用的Locust文件')
    
    args = parser.parse_args()
    
    run_futures_test(
        host=args.host,
        users=args.users,
        spawn_rate=args.spawn_rate,
        run_time=args.run_time,
        test_type=args.type,
        locustfile=args.script
    )

if __name__ == "__main__":
    main()
