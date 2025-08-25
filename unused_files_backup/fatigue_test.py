"""
疲劳测试实现
"""

import os
import sys
import time
import subprocess
import logging
import argparse
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import threading
import signal
import psutil

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("fatigue_test.log"),
        logging.StreamHandler()
    ]
)
# 已由logger_config导入
# logger = logging.getLogger(__name__)

class FatigueTest:
    """疲劳测试类"""
    
    def __init__(
        self,
        name: str,
        host: str,
        users: int,
        spawn_rate: int,
        duration_hours: float,
        check_interval_minutes: int = 5,
        locustfile: str = "locustfile.py",
        results_dir: str = "results"
    ):
        self.name = name
        self.host = host
        self.users = users
        self.spawn_rate = spawn_rate
        self.duration_hours = duration_hours
        self.check_interval_minutes = check_interval_minutes
        self.locustfile = locustfile
        self.results_dir = results_dir
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.process = None
        self.monitor_thread = None
        self.stop_monitoring = False
        self.start_time = None
        self.end_time = None
        self.resource_data = []
        
        # 确保结果目录存在
        if not os.path.exists(self.results_dir):
            os.makedirs(self.results_dir)
    
    def get_command(self) -> List[str]:
        """获取Locust命令"""
        # 将小时转换为秒
        duration_seconds = int(self.duration_hours * 3600)
        duration_str = f"{duration_seconds}s"
        
        return [
            "locust",
            "-f", self.locustfile,
            "--host", self.host,
            "--headless",
            "--users", str(self.users),
            "--spawn-rate", str(self.spawn_rate),
            "--run-time", duration_str,
            "--csv", os.path.join(self.results_dir, f"fatigue_{self.name}_{self.timestamp}"),
            "--html", os.path.join(self.results_dir, f"fatigue_{self.name}_report_{self.timestamp}.html")
        ]
    
    def monitor_resources(self):
        """监控资源使用情况"""
        logger.info("开始监控系统资源")
        
        while not self.stop_monitoring:
            try:
                # 获取进程信息
                if self.process and self.process.poll() is None:
                    process = psutil.Process(self.process.pid)
                    
                    # 收集CPU和内存使用情况
                    cpu_percent = process.cpu_percent(interval=1)
                    memory_info = process.memory_info()
                    memory_percent = process.memory_percent()
                    
                    # 收集系统信息
                    system_cpu = psutil.cpu_percent()
                    system_memory = psutil.virtual_memory()
                    
                    # 记录数据
                    timestamp = datetime.now()
                    elapsed = (timestamp - self.start_time).total_seconds() / 60  # 分钟
                    
                    data = {
                        "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                        "elapsed_minutes": elapsed,
                        "process_cpu_percent": cpu_percent,
                        "process_memory_rss": memory_info.rss,
                        "process_memory_percent": memory_percent,
                        "system_cpu_percent": system_cpu,
                        "system_memory_percent": system_memory.percent
                    }
                    
                    self.resource_data.append(data)
                    
                    # 每10次记录输出一次日志
                    if len(self.resource_data) % 10 == 0:
                        logger.info(f"资源监控 - 已运行: {elapsed:.1f}分钟, "
                                   f"进程CPU: {cpu_percent:.1f}%, "
                                   f"进程内存: {memory_info.rss / (1024 * 1024):.1f}MB, "
                                   f"系统CPU: {system_cpu:.1f}%")
                
                # 休眠指定时间
                time.sleep(self.check_interval_minutes * 60)
                
            except Exception as e:
                logger.error(f"监控资源时发生错误: {str(e)}")
                time.sleep(60)  # 发生错误时，等待1分钟后重试
    
    def save_resource_data(self):
        """保存资源监控数据"""
        if not self.resource_data:
            logger.warning("没有资源监控数据可保存")
            return
        
        try:
            # 保存为CSV
            csv_file = os.path.join(self.results_dir, f"fatigue_{self.name}_resources_{self.timestamp}.csv")
            
            with open(csv_file, 'w', encoding='utf-8') as f:
                # 写入标题行
                headers = list(self.resource_data[0].keys())
                f.write(",".join(headers) + "\n")
                
                # 写入数据行
                for data in self.resource_data:
                    values = [str(data[h]) for h in headers]
                    f.write(",".join(values) + "\n")
            
            logger.info(f"资源监控数据已保存到: {csv_file}")
            
            # 尝试生成图表
            try:
                self.generate_resource_charts()
            except Exception as e:
                logger.error(f"生成资源图表时发生错误: {str(e)}")
                
        except Exception as e:
            logger.error(f"保存资源数据时发生错误: {str(e)}")
    
    def generate_resource_charts(self):
        """生成资源使用图表"""
        try:
            import matplotlib.pyplot as plt
            import pandas as pd
            
            # 将数据转换为DataFrame
            df = pd.DataFrame(self.resource_data)
            
            # 转换时间戳列为datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # 创建图表
            plt.figure(figsize=(12, 10))
            
            # CPU使用率图表
            plt.subplot(2, 1, 1)
            plt.plot(df['elapsed_minutes'], df['process_cpu_percent'], label='进程CPU使用率')
            plt.plot(df['elapsed_minutes'], df['system_cpu_percent'], label='系统CPU使用率')
            plt.title('CPU使用率随时间变化')
            plt.xlabel('运行时间(分钟)')
            plt.ylabel('CPU使用率(%)')
            plt.grid(True)
            plt.legend()
            
            # 内存使用图表
            plt.subplot(2, 1, 2)
            plt.plot(df['elapsed_minutes'], df['process_memory_rss'] / (1024 * 1024), label='进程内存使用(MB)')
            plt.plot(df['elapsed_minutes'], df['system_memory_percent'], label='系统内存使用率(%)')
            plt.title('内存使用随时间变化')
            plt.xlabel('运行时间(分钟)')
            plt.ylabel('内存使用')
            plt.grid(True)
            plt.legend()
            
            plt.tight_layout()
            
            # 保存图表
            chart_file = os.path.join(self.results_dir, f"fatigue_{self.name}_resources_{self.timestamp}.png")
            plt.savefig(chart_file)
            plt.close()
            
            logger.info(f"资源监控图表已保存到: {chart_file}")
            
        except ImportError:
            logger.warning("无法生成图表，缺少matplotlib或pandas库")
    
    def run(self) -> bool:
        """运行疲劳测试"""
        cmd = self.get_command()
        logger.info(f"开始疲劳测试: {self.name}")
        logger.info(f"目标主机: {self.host}")
        logger.info(f"并发用户数: {self.users}")
        logger.info(f"持续时间: {self.duration_hours} 小时")
        logger.info(f"命令: {' '.join(cmd)}")
        
        try:
            # 记录开始时间
            self.start_time = datetime.now()
            self.end_time = self.start_time + timedelta(hours=self.duration_hours)
            
            logger.info(f"开始时间: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
            logger.info(f"预计结束时间: {self.end_time.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 启动资源监控线程
            self.stop_monitoring = False
            self.monitor_thread = threading.Thread(target=self.monitor_resources)
            self.monitor_thread.daemon = True
            self.monitor_thread.start()
            
            # 运行Locust命令
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True
            )
            
            # 实时输出日志
            for line in iter(self.process.stdout.readline, ''):
                logger.info(line.strip())
                if not line:
                    break
            
            # 等待进程完成
            self.process.wait()
            
            # 停止监控线程
            self.stop_monitoring = True
            if self.monitor_thread:
                self.monitor_thread.join(timeout=60)
            
            # 保存资源监控数据
            self.save_resource_data()
            
            # 记录结束时间
            actual_end_time = datetime.now()
            actual_duration = (actual_end_time - self.start_time).total_seconds() / 3600  # 小时
            
            logger.info(f"疲劳测试结束")
            logger.info(f"实际结束时间: {actual_end_time.strftime('%Y-%m-%d %H:%M:%S')}")
            logger.info(f"实际持续时间: {actual_duration:.2f} 小时")
            
            if self.process.returncode == 0:
                logger.info(f"疲劳测试成功完成")
                return True
            else:
                logger.error(f"疲劳测试失败，返回码: {self.process.returncode}")
                return False
                
        except KeyboardInterrupt:
            logger.info("收到中断信号，正在停止测试...")
            if self.process:
                self.process.terminate()
                try:
                    self.process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    self.process.kill()
            
            self.stop_monitoring = True
            if self.monitor_thread:
                self.monitor_thread.join(timeout=60)
            
            # 保存已收集的资源监控数据
            self.save_resource_data()
            
            logger.info("测试已手动停止")
            return False
            
        except Exception as e:
            logger.error(f"运行疲劳测试时发生错误: {str(e)}")
            
            # 尝试停止进程
            if self.process:
                try:
                    self.process.terminate()
                except:
                    pass
            
            self.stop_monitoring = True
            if self.monitor_thread:
                self.monitor_thread.join(timeout=60)
            
            # 保存已收集的资源监控数据
            self.save_resource_data()
            
            return False

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='运行疲劳测试')
    parser.add_argument('--name', default='fatigue_test', help='测试名称')
    parser.add_argument('--host', required=True, help='目标主机URL')
    parser.add_argument('--users', type=int, default=20, help='并发用户数')
    parser.add_argument('--spawn-rate', type=int, default=2, help='每秒生成的用户数')
    parser.add_argument('--duration', type=float, default=1.0, help='测试持续时间(小时)')
    parser.add_argument('--interval', type=int, default=5, help='资源检查间隔(分钟)')
    parser.add_argument('--locustfile', default='locustfile.py', help='Locust文件路径')
    
    args = parser.parse_args()
    
    fatigue_test = FatigueTest(
        name=args.name,
        host=args.host,
        users=args.users,
        spawn_rate=args.spawn_rate,
        duration_hours=args.duration,
        check_interval_minutes=args.interval,
        locustfile=args.locustfile
    )
    
    fatigue_test.run()

if __name__ == "__main__":
    main()
