"""
期货交易性能测试入口脚本（修复版）
"""

import os
import sys
import json
import logging
import argparse
from datetime import datetime

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='运行期货交易性能测试')
    
    try:
        # 导入配置
        from src.config.futures_test_config import TEST_MODE_PERFORMANCE, TEST_MODE_FATIGUE, DEFAULT_CONFIG
        
        # 添加命令行参数
        parser.add_argument('--host', default=DEFAULT_CONFIG["host"], help='API主机地址')
        parser.add_argument('--users', type=int, default=DEFAULT_CONFIG["users"], help='并发用户数')
        parser.add_argument('--spawn-rate', type=int, default=DEFAULT_CONFIG["spawn_rate"], help='每秒增加的用户数')
        parser.add_argument('--run-time', default=DEFAULT_CONFIG["run_time"], help='测试运行时间，如1m, 5m, 1h')
        parser.add_argument('--mode', choices=[TEST_MODE_PERFORMANCE, TEST_MODE_FATIGUE], default=DEFAULT_CONFIG["test_mode"], help='测试模式：性能测试或疲劳测试')
        parser.add_argument('--oc-users-ratio', type=float, default=0.5, help='开平仓模式用户比例，默认0.5表示50%')
        parser.add_argument('--oc-credentials', default='oc_user_credentials.json', help='开平仓模式用户凭证文件路径')
        parser.add_argument('--bs-credentials', default='bs_user_credentials.json', help='买卖模式用户凭证文件路径')
        parser.add_argument('--symbols', default='futures_symbols.json', help='期货标的配置文件路径')
        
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
        logger.info(f"开平仓模式用户比例: {args.oc_users_ratio * 100}%")
        logger.info(f"开平仓模式用户数: {int(args.users * args.oc_users_ratio)}")
        logger.info(f"买卖模式用户数: {args.users - int(args.users * args.oc_users_ratio)}")
        logger.info(f"开平仓模式用户凭证文件: {args.oc_credentials}")
        logger.info(f"买卖模式用户凭证文件: {args.bs_credentials}")
        logger.info(f"期货标的配置: {args.symbols}")
        logger.info("=" * 50)
        
        # 检查配置文件
        check_config_files(args.oc_credentials, args.bs_credentials, args.symbols)
        
        # 运行测试
        run_futures_test(
            host=args.host,
            users=args.users,
            spawn_rate=args.spawn_rate,
            run_time=args.run_time,
            mode=args.mode,
            oc_users_ratio=args.oc_users_ratio,
            oc_credentials_file=args.oc_credentials,
            bs_credentials_file=args.bs_credentials,
            symbols_file=args.symbols
        )
        
        logger.info("测试完成")
        return 0
    except ImportError as e:
        logger.error(f"导入模块失败: {e}")
        logger.info("请确保已正确安装所有依赖并且目录结构正确")
        return 1
    except Exception as e:
        logger.error(f"测试失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return 1

def check_config_files(oc_credentials_file, bs_credentials_file, symbols_file):
    """
    检查配置文件是否存在，不存在则创建示例文件
    
    参数:
    - oc_credentials_file: 开平仓模式用户凭证文件路径
    - bs_credentials_file: 买卖模式用户凭证文件路径
    - symbols_file: 期货标的配置文件路径
    """
    try:
        # 导入配置模块
        from src.config.credentials import create_example_credentials
        from src.config.futures_test_config import SYMBOLS_CONFIG
        
        # 检查开平仓模式用户凭证文件
        if not os.path.exists(oc_credentials_file):
            logger.warning(f"未找到开平仓模式用户凭证文件 {oc_credentials_file}，创建示例文件")
            create_example_credentials(oc_credentials_file, mode="OC")
        
        # 检查买卖模式用户凭证文件
        if not os.path.exists(bs_credentials_file):
            logger.warning(f"未找到买卖模式用户凭证文件 {bs_credentials_file}，创建示例文件")
            create_example_credentials(bs_credentials_file, mode="BS")
        
        # 检查期货标的配置文件
        if not os.path.exists(symbols_file):
            logger.warning(f"未找到期货标的配置文件 {symbols_file}，创建示例文件")
            with open(symbols_file, 'w', encoding='utf-8') as f:
                json.dump(SYMBOLS_CONFIG, f, indent=2)
            logger.info(f"已创建示例期货标的配置文件: {symbols_file}")
    except ImportError as e:
        logger.error(f"导入配置模块失败: {e}")
        logger.info("将使用默认配置")

def run_futures_test(host, users, spawn_rate, run_time, mode,
                    oc_users_ratio=0.5, oc_credentials_file="oc_user_credentials.json",
                    bs_credentials_file="bs_user_credentials.json", symbols_file="futures_symbols.json"):
    """
    运行期货交易测试
    
    参数:
    - host: API主机地址
    - users: 并发用户数
    - spawn_rate: 每秒增加的用户数
    - run_time: 测试运行时间
    - mode: 测试模式
    - oc_users_ratio: 开平仓模式用户比例
    - oc_credentials_file: 开平仓模式用户凭证文件路径
    - bs_credentials_file: 买卖模式用户凭证文件路径
    - symbols_file: 期货标的配置文件路径
    """
    try:
        import subprocess
        import sys
        
        # 导入配置和工具
        from src.config.futures_test_config import TEST_MODE_PERFORMANCE, TEST_MODE_FATIGUE
        
        # 计算开平仓和买卖模式用户数量
        oc_users = int(users * oc_users_ratio)
        bs_users = users - oc_users
        
        # 批量登录阶段
        logger.info("开始批量用户登录...")
        try:
            from src.utils.token_manager import token_manager
            oc_success, bs_success = token_manager.batch_login_users(oc_credentials_file, bs_credentials_file)
            logger.info(f"批量登录完成，共登录 {oc_success + bs_success} 个用户 (开平仓: {oc_success}, 买卖: {bs_success})")
        except Exception as e:
            logger.error(f"批量登录失败: {e}")
            logger.info("将使用原始登录方式")
            # 如果导入失败，使用原始的futures_trading_advanced.py
            subprocess.run([
                sys.executable, "futures_trading_advanced.py",
                "--mode", mode,
                "--users", str(users),
                "--spawn-rate", str(spawn_rate),
                "--run-time", run_time
            ], check=True)
            return
        
        # 启动任务调度器
        try:
            from src.core.trading_base import start_scheduler
            start_scheduler()
            logger.info("任务调度器已启动")
        except Exception as e:
            logger.error(f"启动任务调度器失败: {e}")
        
        # 统一测试阶段
        logger.info(f"开始{mode}测试...")
        
        # 构建Locust命令
        locust_cmd = [
            sys.executable, "-m", "locust",
            "-f", "futures_trading_advanced.py",  # 仍然使用原始文件
            "--host", host,
            "--headless",
            "-u", str(users),
            "-r", str(spawn_rate),
            "--run-time", run_time,
            "--html", f"futures_test_{mode}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        ]
        
        # 添加测试模式参数
        if mode == TEST_MODE_PERFORMANCE:
            locust_cmd.extend(["--class-picker", "PerformanceTestUser"])
        else:
            locust_cmd.extend(["--class-picker", "FatigueTestUser"])
        
        # 运行Locust
        try:
            subprocess.run(locust_cmd, check=True)
            logger.info(f"{mode}测试完成")
        except subprocess.CalledProcessError as e:
            logger.error(f"{mode}测试失败: {e}")
        except KeyboardInterrupt:
            logger.info("测试被用户中断")
    except Exception as e:
        logger.error(f"运行测试失败: {e}")
        import traceback
        logger.error(traceback.format_exc())

if __name__ == "__main__":
    sys.exit(main())
