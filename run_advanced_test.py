"""
运行高级期货交易测试
"""

import os
import sys
import json
import logging
import argparse
from datetime import datetime
from futures_trading_advanced import run_futures_test
from futures_test_config import TEST_MODE_PERFORMANCE, TEST_MODE_FATIGUE, DEFAULT_CONFIG


# 自动同步配置
try:
    import auto_sync_config
    auto_sync_config.auto_sync_config()
except ImportError:
    print("警告: 无法导入auto_sync_config模块，配置可能不一致")
# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='运行高级期货交易测试')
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
    
    # 检查配置文件
    check_config_files(args.oc_credentials, args.bs_credentials, args.symbols)
    
    # 打印测试配置
    logger.info("=" * 50)
    logger.info("高级期货交易测试")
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
    
    # 运行测试
    try:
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
    except KeyboardInterrupt:
        logger.info("测试被用户中断")
    except Exception as e:
        logger.error(f"测试失败: {e}")
        return 1
    
    return 0

def check_config_files(oc_credentials_file, bs_credentials_file, symbols_file):
    """检查配置文件是否存在，不存在则创建示例文件"""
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
        create_example_symbols(symbols_file)

def create_example_credentials(file_path, mode="OC"):
    """创建示例用户凭证文件"""
    if mode == "OC":
        example_credentials = [
            {"id": 1001, "email": "user1@example.com", "password": "password1", "mode": "OC"},
            {"id": 1002, "email": "user2@example.com", "password": "password2", "mode": "OC"},
            {"id": 1003, "email": "user3@example.com", "password": "password3", "mode": "OC"}
        ]
        logger.info(f"已创建示例开平仓模式用户凭证文件: {file_path}")
    else:  # BS模式
        example_credentials = [
            {"id": 2001, "email": "user4@example.com", "password": "password4", "mode": "BS"},
            {"id": 2002, "email": "user5@example.com", "password": "password5", "mode": "BS"},
            {"id": 2003, "email": "user6@example.com", "password": "password6", "mode": "BS"}
        ]
        logger.info(f"已创建示例买卖模式用户凭证文件: {file_path}")
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(example_credentials, f, indent=2)

def create_example_symbols(file_path):
    """创建示例期货标的配置文件"""
    from futures_test_config import SYMBOLS_CONFIG
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(SYMBOLS_CONFIG, f, indent=2)
    
    logger.info(f"已创建示例期货标的配置文件: {file_path}")

if __name__ == "__main__":
    sys.exit(main())
