#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
清理备份文件和临时文件
"""

import os
import shutil
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("cleanup_backup")

# 需要清理的备份文件后缀
BACKUP_SUFFIXES = [
    ".bak",
    ".bak_import",
    ".bak_import_update",
    ".bak_adapter",
    ".bak_config",
    ".bak_fix",
    ".bak_symbols",
    ".bak2",
    ".bak3",
    ".bak4",
    ".bak5",
    ".new"
]

def create_backup_dir():
    """创建备份目录"""
    backup_dir = "backup_files_extra"
    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)
        logger.info(f"创建备份目录: {backup_dir}")
    return backup_dir

def cleanup_backup_files():
    """清理备份文件"""
    backup_dir = create_backup_dir()
    deleted_count = 0
    
    # 遍历当前目录中的所有文件
    for filename in os.listdir("."):
        if os.path.isfile(filename):
            # 检查文件是否是备份文件
            is_backup = False
            for suffix in BACKUP_SUFFIXES:
                if filename.endswith(suffix):
                    is_backup = True
                    break
            
            if is_backup:
                # 备份文件
                backup_path = os.path.join(backup_dir, filename)
                shutil.copy2(filename, backup_path)
                logger.info(f"备份文件: {filename} -> {backup_path}")
                
                # 删除文件
                os.remove(filename)
                logger.info(f"删除文件: {filename}")
                deleted_count += 1
    
    logger.info(f"完成清理。已删除 {deleted_count} 个备份文件，备份在 {backup_dir} 目录")

if __name__ == "__main__":
    logger.info("开始清理备份文件...")
    cleanup_backup_files()
