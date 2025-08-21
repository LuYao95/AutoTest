"""
运行期货交易集成测试
"""

import os
import sys
import json
import logging
import argparse
from datetime import datetime
from futures_trading_test_integrated import run_futures_test

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("futures_test_run.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='运行期货交易性能测试')
    parser.add_argument('--host', default='http://192.168.110.190:32035', help='API主机地址')
    parser.add_argument('--users', type=int, default=10, help='并发用户数')
    parser.add_argument('--spawn-rate', type=int, default=1, help='每秒增加的用户数')
    parser.add_argument('--run-time', default='1m', help='测试运行时间，如1m, 5m, 1h')
    parser.add_argument('--type', choices=['concurrent', 'fatigue'], default='concurrent', help='测试类型：并发测试或疲劳测试')
    parser.add_argument('--credentials', default='user_credentials.json', help='用户凭证文件路径')
    parser.add_argument('--symbols', default='futures_symbols.json', help='期货标的配置文件路径')
    
    args = parser.parse_args()
    
    # 检查配置文件
    check_config_files(args.credentials, args.symbols)
    
    # 打印测试配置
    logger.info("=" * 50)
    logger.info("期货交易性能测试")
    logger.info("=" * 50)
    logger.info(f"测试类型: {args.type}")
    logger.info(f"API主机: {args.host}")
    logger.info(f"并发用户数: {args.users}")
    logger.info(f"用户增长速率: {args.spawn_rate} 用户/秒")
    logger.info(f"测试时长: {args.run_time}")
    logger.info(f"用户凭证文件: {args.credentials}")
    logger.info(f"期货标的配置: {args.symbols}")
    logger.info("=" * 50)
    
    # 运行测试
    try:
        run_futures_test(args.host, args.users, args.spawn_rate, args.run_time, args.type)
        logger.info("测试完成")
    except KeyboardInterrupt:
        logger.info("测试被用户中断")
    except Exception as e:
        logger.error(f"测试失败: {e}")
        return 1
    
    return 0

def check_config_files(credentials_file, symbols_file):
    """检查配置文件是否存在，不存在则创建示例文件"""
    # 检查用户凭证文件
    if not os.path.exists(credentials_file):
        logger.warning(f"未找到用户凭证文件 {credentials_file}，创建示例文件")
        create_example_credentials(credentials_file)
    
    # 检查期货标的配置文件
    if not os.path.exists(symbols_file):
        logger.warning(f"未找到期货标的配置文件 {symbols_file}，创建示例文件")
        create_example_symbols(symbols_file)

def create_example_credentials(file_path):
    """创建示例用户凭证文件"""
    example_credentials = [
        {"id": 1001, "email": "user1@example.com", "password": "password1"},
        {"id": 1002, "email": "user2@example.com", "password": "password2"},
        {"id": 1003, "email": "user3@example.com", "password": "password3"},
        {"id": 1004, "email": "user4@example.com", "password": "password4"},
        {"id": 1005, "email": "user5@example.com", "password": "password5"}
    ]
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(example_credentials, f, indent=2)
    
    logger.info(f"已创建示例用户凭证文件: {file_path}")

def create_example_symbols(file_path):
    """创建示例期货标的配置文件"""
    example_symbols = {
        "symbols": [
            "GC2512",
            "SI2512",
            "CL2512",
            "HG2512",
            "PA2512"
        ],
        "default_symbol": "GC2512"
    }
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(example_symbols, f, indent=2)
    
    logger.info(f"已创建示例期货标的配置文件: {file_path}")

if __name__ == "__main__":
    sys.exit(main())
