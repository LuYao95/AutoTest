"""
疲劳测试启动脚本
"""

import os
import sys
import time
import subprocess
import logging
from datetime import datetime
from config import FATIGUE_TEST, RESULTS_DIR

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

def run_fatigue_test():
    """
    运行疲劳测试
    """
    # 创建结果目录
    if not os.path.exists(RESULTS_DIR):
        os.makedirs(RESULTS_DIR)
    
    # 生成时间戳
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 构建结果文件名
    csv_result_file = os.path.join(RESULTS_DIR, f"fatigue_test_stats_{timestamp}.csv")
    html_result_file = os.path.join(RESULTS_DIR, f"fatigue_test_report_{timestamp}.html")
    
    # 构建Locust命令
    cmd = [
        "locust",
        "-f", "locustfile.py",
        "--host", FATIGUE_TEST["host"],
        "--users", str(FATIGUE_TEST["users"]),
        "--spawn-rate", str(FATIGUE_TEST["spawn_rate"]),
        "--run-time", FATIGUE_TEST["run_time"],
        "--headless",  # 无界面模式
        "--csv", os.path.join(RESULTS_DIR, f"fatigue_test_{timestamp}"),  # CSV结果前缀
        "--html", html_result_file,  # HTML报告
    ]
    
    logger.info("启动疲劳测试")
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
            logger.info("疲劳测试完成")
            logger.info(f"结果保存在: {csv_result_file}")
            logger.info(f"HTML报告: {html_result_file}")
            return True
        else:
            logger.error(f"疲劳测试失败，返回码: {process.returncode}")
            return False
            
    except Exception as e:
        logger.error(f"运行测试时发生错误: {str(e)}")
        return False

if __name__ == "__main__":
    run_fatigue_test()
