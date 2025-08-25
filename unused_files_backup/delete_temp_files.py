#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
删除与重构后代码无关的临时文件
"""

import os
import shutil
import sys
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("cleanup")

# 需要删除的文件列表
FILES_TO_DELETE = [
    # 临时测试和修复脚本
    "check_imports.py",
    "update_all_imports.py",
    "test_updated_imports.py",
    "test_fixed_imports.py",
    "test_simple_import.py",
    "fix_imports_short_term.py",
    "update_imports.py",
    "move_symbol_config.py",
    "simple_move_config.py",
    "create_adapter_for_futures_order.py",
    "test_futures_order_adapter.py",
    "fix_futures_order.py",
    "test_symbol_config.py",
    "update_futures_order.py",
    "update_futures_market_price.py",
    
    # 价格修复相关临时脚本
    "fix_zc2512_price.py",
    "fix_zc2512_price_step.py",
    "fix_all_price_steps.py",
    "fix_zm2512_price_step.py",
    "fix_remaining_price_steps.py",
    "fix_nq2512_price_step.py",
    "fix_si2512_price_step.py",
    "price_calculation_update.py",
    "fix_price_calculation_logic.py",
    "test_price_calculation.py",
    "test_new_price_calculation.py",
    
    # 日志修复相关临时脚本
    "fix_logging_system.py",
    "fix_logger.py",
    "fix_logger_errors.py",
    "fix_chinese_encoding.py",
    "find_logger_errors.py",
    "update_logging.py",
    "update_project_logging.py",
    "logging_fix.py",
    "test_fixed_logging.py",
    "test_new_logging.py",
    "test_new_logs.py",
    "test_chinese_log.py",
    "test_chinese_logging.py",
    "test_enhanced_logging.py",
    "demo_logging_system.py",
    
    # 配置管理相关临时脚本
    "sync_configs.py",
    "sync_config_simple.py",
    "config_compatibility.py",
    "update_config_imports.py",
    "test_config_manager.py",
    "test_env_config.py",
    "test_symbol_list_config.py",
    
    # 过时的测试脚本
    "futures_trading_test.py",
    "futures_trading_test_integrated.py",
    "futures_trading_test_optimized.py",
    "run_futures_test.py",
    "run_futures_integrated_test.py",
    "run_futures_test_optimized.py",
    "run_test.py",
    "run_test_fixed.py",
    "run_test_simple.py",
    "test_example_api.py",
    "test_login.py",
    "test_login_correct.py",
    "test_login_direct.py",
    "test_login_simple.py",
    "test_login_with_timeout.py",
    "test_original_login.py",
    "test_logging.py",
    
    # 过时的示例和未使用脚本
    "example_api.py",
    "optiontest.py",
    "port5001_server.py",
    "httpUtil2.py",
    "cleanup_logs.py",
]

def create_backup_dir():
    """创建备份目录"""
    backup_dir = "backup_files"
    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)
        logger.info(f"创建备份目录: {backup_dir}")
    return backup_dir

def backup_and_delete_files():
    """备份并删除文件"""
    backup_dir = create_backup_dir()
    deleted_count = 0
    
    for filename in FILES_TO_DELETE:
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
    logger.info("开始清理临时文件...")
    backup_and_delete_files()
