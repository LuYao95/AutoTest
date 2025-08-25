# -*- coding: utf-8 -*-
"""
期货交易性能测试入口脚本（简化版）
"""

import os
import sys
import json
import logging
import argparse
from datetime import datetime


# 自动同步配置
try:
    import auto_sync_config
    auto_sync_config.auto_sync_config()
except ImportError:
    print("警告: 无法导入auto_sync_config模块，配置可能不一致")
# 添加当前目录到Python路径
sys.path.append('.')

# 配置日志
# 使用统一日志配置
from src.utils.direct_logger import get_module_logger

# 获取日志记录器
logger = get_module_logger("main")

def main():
    """主函数"""
    try:
        # 导入配置
        from src.config.futures_test_config import TEST_MODE_PERFORMANCE, TEST_MODE_FATIGUE, DEFAULT_CONFIG
        
        parser = argparse.ArgumentParser(description='运行期货交易性能测试')
        
        # 添加命令行参数
        parser.add_argument('--host', default=DEFAULT_CONFIG["host"], help='API主机地址')
        parser.add_argument('--users', type=int, default=DEFAULT_CONFIG["users"], help='并发用户数')
        parser.add_argument('--spawn-rate', type=int, default=DEFAULT_CONFIG["spawn_rate"], help='每秒增加的用户数')
        parser.add_argument('--run-time', default=DEFAULT_CONFIG["run_time"], help='测试运行时间，如1m, 5m, 1h')
        parser.add_argument('--mode', choices=[TEST_MODE_PERFORMANCE, TEST_MODE_FATIGUE], default=DEFAULT_CONFIG["test_mode"], help='测试模式：性能测试或疲劳测试')
        
        args = parser.parse_args()
        
        # 打印测试配置
        logger.info("=" * 50)
        logger.info("期货交易性能测试")
        logger.info("=" * 50)
        logger.info(f"测试模式: {args.mode}")
        logger.info(f"API主机: {args.host}")
        logger.info(f"并发用户数: {args.users}")
        logger.info(f"用户增长速率: {args.spawn_rate} 用户/秒")
        logger.info(f"测试时长: {args.run_time}")
        logger.info("=" * 50)
        
        # 运行测试
        import subprocess
        
        # 构建Locust命令
        locust_cmd = [
            sys.executable, "-m", "locust",
            "-f", "futures_trading_advanced.py",  # 使用原始文件
            "--host", args.host,
            "--headless",
            "-u", str(args.users),
            "-r", str(args.spawn_rate),
            "--run-time", args.run_time,
            "--html", f"futures_test_{args.mode}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        ]
        
        # 添加测试模式参数
        if args.mode == TEST_MODE_PERFORMANCE:
            locust_cmd.extend(["--class-picker", "PerformanceTestUser"])
        else:
            locust_cmd.extend(["--class-picker", "FatigueTestUser"])
        
        # 运行Locust
        try:
            subprocess.run(locust_cmd, check=True)
            logger.info(f"{args.mode}测试完成")
        except subprocess.CalledProcessError as e:
            logger.error(f"{args.mode}测试失败: {e}")
        except KeyboardInterrupt:
            logger.info("测试被用户中断")
        
        logger.info("测试完成")
        return 0
    except ImportError as e:
        logger.error(f"导入模块失败: {e}")
        return 1
    except Exception as e:
        logger.error(f"测试失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return 1

if __name__ == "__main__":
    sys.exit(main())
