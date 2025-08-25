#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
日志清理脚本
"""

import os
import sys
import argparse
from datetime import datetime, timedelta

# 添加当前目录到Python路径
sys.path.append('.')

# 导入日志清理工具
from src.utils.log_cleanup import clean_logs

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="清理旧的日志文件")
    parser.add_argument("--log-dir", default="logs", help="日志目录路径")
    parser.add_argument("--keep-days", type=int, default=7, help="保留最近几天的日志")
    parser.add_argument("--archive", action="store_true", help="归档而不是删除旧日志")
    parser.add_argument("--archive-dir", help="归档目录路径")
    parser.add_argument("--dry-run", action="store_true", help="演习模式，不实际删除文件")
    
    args = parser.parse_args()
    
    clean_logs(
        log_dir=args.log_dir,
        keep_days=args.keep_days,
        archive=args.archive,
        archive_dir=args.archive_dir,
        dry_run=args.dry_run
    )

if __name__ == "__main__":
    main()
