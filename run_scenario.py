"""
运行测试场景的脚本
"""

import os
import sys
import subprocess
import logging
import argparse
import json
from datetime import datetime
from concurrent_test_scenarios import DEFAULT_SCENARIOS, TestScenario

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("run_scenario.log"),
        logging.StreamHandler()
    ]
)
# 已由logger_config导入
# logger = logging.getLogger(__name__)

def list_scenarios():
    """列出所有可用的测试场景"""
    logger.info("可用的测试场景:")
    for name, scenario in DEFAULT_SCENARIOS.items():
        logger.info(f"- {name}: {scenario.description}")

def run_scenario(scenario_name: str, host: str = None):
    """
    运行指定的测试场景
    
    参数:
    - scenario_name: 场景名称
    - host: 目标主机，如果提供则覆盖场景中的主机
    """
    # 检查场景是否存在
    if scenario_name not in DEFAULT_SCENARIOS:
        logger.error(f"未找到测试场景: {scenario_name}")
        logger.info("可用的测试场景:")
        for name in DEFAULT_SCENARIOS:
            logger.info(f"- {name}")
        return False
    
    # 获取场景
    scenario = DEFAULT_SCENARIOS[scenario_name]
    
    # 如果提供了主机，则覆盖场景中的主机
    if host:
        scenario.host = host
    
    # 保存测试配置
    config_file = scenario.save_config()
    logger.info(f"测试配置已保存到: {config_file}")
    
    # 获取命令
    cmd = scenario.get_command()
    logger.info(f"运行测试场景: {scenario_name}")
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
        
        result_files = scenario.get_result_files()
        
        if process.returncode == 0:
            logger.info(f"测试场景 {scenario_name} 完成")
            logger.info(f"结果文件:")
            for name, path in result_files.items():
                if os.path.exists(path):
                    logger.info(f"- {name}: {path}")
            return True
        else:
            logger.error(f"测试场景 {scenario_name} 失败，返回码: {process.returncode}")
            return False
            
    except Exception as e:
        logger.error(f"运行测试场景时发生错误: {str(e)}")
        return False

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='运行测试场景')
    parser.add_argument('--list', action='store_true', help='列出所有可用的测试场景')
    parser.add_argument('--scenario', help='要运行的测试场景名称')
    parser.add_argument('--host', help='目标主机，覆盖场景中的主机')
    
    args = parser.parse_args()
    
    if args.list:
        list_scenarios()
        return
    
    if not args.scenario:
        logger.error("请指定要运行的测试场景")
        parser.print_help()
        return
    
    run_scenario(args.scenario, args.host)

if __name__ == "__main__":
    main()
