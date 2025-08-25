#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
恢复更多必要的文件，包括httpUtil2.py
"""

import os
import shutil
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("restore_more_files")

# 需要恢复的文件
FILES_TO_RESTORE = [
    "httpUtil2.py",
    "redisUtil.py",  # 可能会被其他文件使用
    "sync_config_simple.py",  # auto_sync_config.py需要这个
]

def restore_files():
    """从备份目录恢复文件"""
    backup_dir = "unused_files_backup"
    restored_count = 0
    
    for filename in FILES_TO_RESTORE:
        backup_path = os.path.join(backup_dir, filename)
        if os.path.exists(backup_path):
            # 恢复文件
            shutil.copy2(backup_path, filename)
            logger.info(f"恢复文件: {backup_path} -> {filename}")
            restored_count += 1
        else:
            # 尝试从backup_files目录恢复
            backup_path = os.path.join("backup_files", filename)
            if os.path.exists(backup_path):
                shutil.copy2(backup_path, filename)
                logger.info(f"恢复文件: {backup_path} -> {filename}")
                restored_count += 1
            else:
                logger.warning(f"备份文件不存在: {filename}")
    
    logger.info(f"完成恢复。已恢复 {restored_count} 个文件")

if __name__ == "__main__":
    logger.info("开始恢复更多必要的文件...")
    restore_files()
