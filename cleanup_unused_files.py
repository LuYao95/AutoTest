#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
清理未被关联使用的文件和无用的非py文件
"""

import os
import shutil
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("cleanup_unused")

# 需要删除的无用非py文件
UNUSED_NON_PY_FILES = [
    # 无用的日志文件
    "futures_trading_test.log",
    "login_test.log",
    "login_test_direct.log",
    "original_login_test.log",
    
    # 过时的README文件
    "README_FUTURES.md",
    "README_FUTURES_INTEGRATED.md",
    "README_FUTURES_OPTIMIZED.md",
    
    # 过时的分析报告
    "price_calculation_summary.md",
    "price_calculation_update_summary.md",
    "price_step_fix_summary.md",
    "logging_system_summary.md",
    "logging_system_documentation.md",
    "zc2512_price_analysis.md",
    "SI2512价格步长分析.md",
    "SI2512价格步长问题解决方案.md",
    "配置迁移总结.md",
    "配置迁移扫描结果.md",
    "配置修复总结.md",
    "重构修改总结.md",
    "重构结果总结.md",
    "重构后标的配置分析.md",
    "重构后测试结果分析.md",
    "标的配置使用情况分析.md",
    "配置文件分析.md",
    "环境配置分析.md",
    "测试结果分析.md",
    "配置管理方案实施总结.md",
    "配置管理完善总结.md",
    
    # 过时的示例文件
    "EXAMPLES.md",
    "market_price_response_example.json",
    "env_config.json.example",
    
    # 过时的HTML报告（保留最新的）
    "futures_test_fatigue_20250825_161331.html",
    "futures_test_fatigue_20250825_163419.html",
    "futures_test_fatigue_20250825_164241.html",
    "futures_test_fatigue_20250825_165217.html",
    "futures_test_fatigue_20250825_172353.html",
    "futures_test_fatigue_20250825_174223.html",
    "futures_test_performance_20250825_161409.html",
    "futures_test_performance_20250825_163504.html",
    "futures_test_performance_20250825_164326.html",
    "futures_test_performance_20250825_165241.html",
    "futures_test_performance_20250825_174249.html",
]

# 需要删除的未被关联使用的py文件
UNUSED_PY_FILES = [
    # 过时的工具类
    "LoginUtil.py",
    "Login_Token.py",
    "mysqlConnector.py",
    "redisUtil.py",
    "register.py",
    
    # 过时的测试和分析脚本
    "analyze_results.py",
    "concurrent_test_scenarios.py",
    "custom_test.py",
    "error_analyzer.py",
    "fatigue_test.py",
    
    # 临时清理脚本
    "cleanup_backup_files.py",
    "delete_temp_files.py",
    "cleanup_files_list.md",
]

def create_backup_dir():
    """创建备份目录"""
    backup_dir = "unused_files_backup"
    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)
        logger.info(f"创建备份目录: {backup_dir}")
    return backup_dir

def backup_and_delete_files():
    """备份并删除文件"""
    backup_dir = create_backup_dir()
    deleted_count = 0
    
    # 删除无用的非py文件
    for filename in UNUSED_NON_PY_FILES:
        if os.path.exists(filename):
            # 备份文件
            backup_path = os.path.join(backup_dir, filename)
            shutil.copy2(filename, backup_path)
            logger.info(f"备份文件: {filename} -> {backup_path}")
            
            # 删除文件
            os.remove(filename)
            logger.info(f"删除文件: {filename}")
            deleted_count += 1
        else:
            logger.warning(f"文件不存在: {filename}")
    
    # 删除未被关联使用的py文件
    for filename in UNUSED_PY_FILES:
        if os.path.exists(filename):
            # 备份文件
            backup_path = os.path.join(backup_dir, filename)
            shutil.copy2(filename, backup_path)
            logger.info(f"备份文件: {filename} -> {backup_path}")
            
            # 删除文件
            os.remove(filename)
            logger.info(f"删除文件: {filename}")
            deleted_count += 1
        else:
            logger.warning(f"文件不存在: {filename}")
    
    logger.info(f"完成清理。已删除 {deleted_count} 个文件，备份在 {backup_dir} 目录")

if __name__ == "__main__":
    logger.info("开始清理未被关联使用的文件和无用的非py文件...")
    backup_and_delete_files()
