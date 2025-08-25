"""
全面修复日志记录系统，确保日志正确写入文件

该脚本会：
1. 创建统一的日志目录结构
2. 修复日志配置模块
3. 添加日志初始化到主要运行脚本
4. 确保中文日志正确显示
"""

import os
import sys
import re
import shutil
import logging
from datetime import datetime

# 添加当前目录到Python路径
sys.path.append('.')

# 设置基本日志配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)

# 获取日志记录器
logger = logging.getLogger("fix_logging")

# 日志目录配置
LOG_DIR = "runtime_logs"  # 新的统一日志目录
LOG_SUBDIRS = ["api", "core", "utils", "test"]  # 子目录

# 模块日志文件映射
MODULE_LOG_FILES = {
    "token_manager": f"{LOG_DIR}/utils/token_manager.log",
    "token_storage": f"{LOG_DIR}/utils/token_storage.log",
    "futures_position": f"{LOG_DIR}/api/futures_position.log",
    "futures_order": f"{LOG_DIR}/api/futures_order.log",
    "futures_market_price": f"{LOG_DIR}/api/futures_market.log",
    "futures_trading_advanced": f"{LOG_DIR}/core/futures_trading.log",
    "locust": f"{LOG_DIR}/test/locust.log",
    "main": f"{LOG_DIR}/main.log"
}

def backup_file(file_path):
    """备份文件"""
    if not os.path.exists(file_path):
        logger.warning(f"文件不存在，无需备份: {file_path}")
        return None
    
    # 创建备份目录
    backup_dir = "backups"
    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)
    
    # 生成备份文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.basename(file_path)
    backup_path = os.path.join(backup_dir, f"{filename}.{timestamp}")
    
    # 复制文件
    shutil.copy2(file_path, backup_path)
    logger.info(f"已备份文件: {file_path} -> {backup_path}")
    
    return backup_path

def create_log_directories():
    """创建日志目录结构"""
    # 创建主日志目录
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)
        logger.info(f"创建主日志目录: {LOG_DIR}")
    
    # 创建子目录
    for subdir in LOG_SUBDIRS:
        subdir_path = os.path.join(LOG_DIR, subdir)
        if not os.path.exists(subdir_path):
            os.makedirs(subdir_path)
            logger.info(f"创建日志子目录: {subdir_path}")
    
    # 创建空的日志文件
    for module, log_file in MODULE_LOG_FILES.items():
        log_dir = os.path.dirname(log_file)
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # 创建空日志文件
        if not os.path.exists(log_file):
            with open(log_file, 'w', encoding='utf-8') as f:
                pass
            logger.info(f"创建空日志文件: {log_file}")

def fix_logger_config():
    """修复日志配置模块"""
    file_path = "src/utils/logger_config.py"
    
    # 备份文件
    backup_file(file_path)
    
    # 读取文件内容
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 修改日志目录路径
    new_content = re.sub(
        r'"file":\s*"logs/([^"]+)"',
        f'"file": "{LOG_DIR}/\\1"',
        content
    )
    
    # 确保使用UTF-8编码
    new_content = re.sub(
        r'logging\.FileHandler\(([^,]+),\s*mode=\'([^\']+)\'\)',
        r'logging.FileHandler(\1, mode="\2", encoding="utf-8")',
        new_content
    )
    
    # 修复日志目录创建逻辑
    new_content = re.sub(
        r'if not os\.path\.exists\("([^"]+)"\):\s*os\.makedirs\("([^"]+)"\)',
        r'log_dir = os.path.dirname(log_file)\n    if log_dir and not os.path.exists(log_dir):\n        os.makedirs(log_dir)',
        new_content
    )
    
    # 写入修改后的内容
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    logger.info(f"修复了日志配置模块: {file_path}")

def create_direct_logger_module():
    """创建直接的日志模块，避免循环导入"""
    file_path = "src/utils/direct_logger.py"
    
    content = """\"\"\"
直接的日志模块，避免循环导入问题
\"\"\"

import os
import logging
from logging.handlers import RotatingFileHandler

# 日志目录
LOG_DIR = "runtime_logs"

def setup_logger(name, log_file=None, level=logging.INFO, max_bytes=10*1024*1024, backup_count=5):
    \"\"\"
    设置日志记录器
    
    参数:
    - name: 日志记录器名称
    - log_file: 日志文件路径，如果为None则不记录到文件
    - level: 日志级别
    - max_bytes: 日志文件最大字节数，超过后自动轮转
    - backup_count: 保留的备份文件数量
    
    返回:
    - 配置好的日志记录器
    \"\"\"
    # 获取日志记录器
    logger = logging.getLogger(name)
    
    # 如果已经有处理器，说明已经配置过，直接返回
    if logger.handlers:
        return logger
    
    # 设置日志级别
    logger.setLevel(level)
    
    # 创建格式化器
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 如果指定了日志文件，创建文件处理器
    if log_file:
        # 确保日志目录存在
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # 创建文件处理器
        file_handler = RotatingFileHandler(
            log_file,
            mode='a',
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger

# 预定义的日志文件
MODULE_LOG_FILES = {
    "token_manager": f"{LOG_DIR}/utils/token_manager.log",
    "token_storage": f"{LOG_DIR}/utils/token_storage.log",
    "futures_position": f"{LOG_DIR}/api/futures_position.log",
    "futures_order": f"{LOG_DIR}/api/futures_order.log",
    "futures_market_price": f"{LOG_DIR}/api/futures_market.log",
    "futures_trading_advanced": f"{LOG_DIR}/core/futures_trading.log",
    "locust": f"{LOG_DIR}/test/locust.log",
    "main": f"{LOG_DIR}/main.log"
}

# 初始化日志目录
def init_log_directories():
    \"\"\"初始化日志目录结构\"\"\"
    # 创建主日志目录
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)
    
    # 创建子目录
    for log_file in MODULE_LOG_FILES.values():
        log_dir = os.path.dirname(log_file)
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)

# 获取模块日志记录器
def get_module_logger(module_name):
    \"\"\"
    获取模块的日志记录器
    
    参数:
    - module_name: 模块名称
    
    返回:
    - 配置好的日志记录器
    \"\"\"
    # 初始化日志目录
    init_log_directories()
    
    # 获取日志文件路径
    log_file = MODULE_LOG_FILES.get(module_name)
    if not log_file:
        log_file = f"{LOG_DIR}/{module_name}.log"
    
    # 设置日志记录器
    return setup_logger(module_name, log_file, level=logging.DEBUG)

# 导出函数
__all__ = ['setup_logger', 'get_module_logger', 'init_log_directories']
"""
    
    # 写入文件
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info(f"创建了直接的日志模块: {file_path}")

def fix_run_simple():
    """修复run_simple.py脚本中的日志初始化"""
    file_path = "run_simple.py"
    
    # 备份文件
    backup_file(file_path)
    
    # 读取文件内容
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 修改日志导入和初始化
    new_content = re.sub(
        r'from src\.utils\.logger_config import get_logger\s*\n\s*# 获取日志记录器\s*\nlogger = get_logger\(__name__\)',
        'from src.utils.direct_logger import get_module_logger\n\n# 获取日志记录器\nlogger = get_module_logger("main")',
        content
    )
    
    # 写入修改后的内容
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    logger.info(f"修复了运行脚本中的日志初始化: {file_path}")

def create_locust_event_logger():
    """创建Locust事件日志记录器"""
    file_path = "locust_logger.py"
    
    content = """\"\"\"
Locust事件日志记录器
\"\"\"

import logging
from locust import events
from src.utils.direct_logger import get_module_logger

# 获取Locust日志记录器
logger = get_module_logger("locust")

# 请求成功事件处理
@events.request_success.add_listener
def on_request_success(request_type, name, response_time, response_length, **kwargs):
    \"\"\"记录请求成功事件\"\"\"
    logger.info(f"请求成功: {request_type} {name}, 响应时间: {response_time}ms, 响应长度: {response_length}")

# 请求失败事件处理
@events.request_failure.add_listener
def on_request_failure(request_type, name, response_time, exception, **kwargs):
    \"\"\"记录请求失败事件\"\"\"
    logger.error(f"请求失败: {request_type} {name}, 响应时间: {response_time}ms, 异常: {exception}")

# 测试开始事件处理
@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    \"\"\"记录测试开始事件\"\"\"
    logger.info(f"测试开始: 用户数: {environment.runner.target_user_count}, 运行时间: {environment.parsed_options.run_time}")

# 测试停止事件处理
@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    \"\"\"记录测试停止事件\"\"\"
    logger.info(f"测试停止: 总请求数: {environment.stats.total.num_requests}, 失败请求数: {environment.stats.total.num_failures}")

# 初始化函数
def init():
    \"\"\"初始化Locust事件日志记录器\"\"\"
    logger.info("Locust事件日志记录器已初始化")

# 导出函数
__all__ = ['init']
"""
    
    # 写入文件
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info(f"创建了Locust事件日志记录器: {file_path}")

def update_futures_trading_advanced():
    """更新futures_trading_advanced.py脚本中的日志初始化"""
    file_path = "futures_trading_advanced.py"
    
    # 备份文件
    backup_file(file_path)
    
    # 读取文件内容
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 添加Locust事件日志记录器导入
    if "import locust_logger" not in content:
        import_pattern = r"from locust import HttpUser, TaskSet, task, between, events, constant, constant_pacing"
        new_import = import_pattern + "\nimport locust_logger"
        content = content.replace(import_pattern, new_import)
    
    # 修改日志导入和初始化
    content = re.sub(
        r'from src\.utils\.logger_config import get_logger\s*\n\s*# 获取日志记录器\s*\nlogger = get_logger\(__name__\)',
        'from src.utils.direct_logger import get_module_logger\n\n# 获取日志记录器\nlogger = get_module_logger("futures_trading_advanced")',
        content
    )
    
    # 添加Locust事件日志记录器初始化
    if "locust_logger.init()" not in content:
        pattern = r"# 全局变量"
        replacement = "# 初始化Locust事件日志记录器\nlocust_logger.init()\n\n# 全局变量"
        content = content.replace(pattern, replacement)
    
    # 写入修改后的内容
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info(f"更新了futures_trading_advanced.py中的日志初始化: {file_path}")

def update_api_modules():
    """更新API模块中的日志初始化"""
    api_modules = [
        "futures_market_price.py",
        "futures_order.py",
        "futures_position.py"
    ]
    
    for module in api_modules:
        file_path = module
        
        # 备份文件
        backup_file(file_path)
        
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 提取模块名
        module_name = module.replace(".py", "")
        
        # 修改日志导入和初始化
        content = re.sub(
            r'from src\.utils\.logger_config import get_logger\s*\n\s*# 获取日志记录器\s*\nlogger = get_logger\(__name__\)',
            f'from src.utils.direct_logger import get_module_logger\n\n# 获取日志记录器\nlogger = get_module_logger("{module_name}")',
            content
        )
        
        # 如果没有找到匹配的模式，检查其他可能的日志配置
        if "get_module_logger" not in content:
            # 查找日志配置部分
            log_config_pattern = r'# 配置日志\s*\nlogging\.basicConfig\([^)]*\)'
            log_config_match = re.search(log_config_pattern, content)
            
            if log_config_match:
                # 替换日志配置
                content = re.sub(
                    log_config_pattern,
                    f'# 配置日志\nfrom src.utils.direct_logger import get_module_logger\n\n# 获取日志记录器\nlogger = get_module_logger("{module_name}")',
                    content
                )
        
        # 写入修改后的内容
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"更新了{module}中的日志初始化: {file_path}")

def update_utils_modules():
    """更新工具模块中的日志初始化"""
    utils_modules = [
        "token_manager.py",
        "token_storage.py"
    ]
    
    for module in utils_modules:
        file_path = module
        
        # 备份文件
        backup_file(file_path)
        
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 提取模块名
        module_name = module.replace(".py", "")
        
        # 修改日志导入和初始化
        content = re.sub(
            r'from src\.utils\.logger_config import get_logger\s*\n\s*# 获取日志记录器\s*\nlogger = get_logger\(__name__\)',
            f'from src.utils.direct_logger import get_module_logger\n\n# 获取日志记录器\nlogger = get_module_logger("{module_name}")',
            content
        )
        
        # 如果没有找到匹配的模式，检查其他可能的日志配置
        if "get_module_logger" not in content:
            # 查找日志配置部分
            log_config_pattern = r'# 配置日志\s*\nlogger = logging\.getLogger\(__name__\)'
            log_config_match = re.search(log_config_pattern, content)
            
            if log_config_match:
                # 替换日志配置
                content = re.sub(
                    log_config_pattern,
                    f'# 配置日志\nfrom src.utils.direct_logger import get_module_logger\n\n# 获取日志记录器\nlogger = get_module_logger("{module_name}")',
                    content
                )
        
        # 写入修改后的内容
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"更新了{module}中的日志初始化: {file_path}")

def create_test_script():
    """创建测试脚本"""
    file_path = "test_fixed_logging.py"
    
    content = """\"\"\"
测试修复后的日志功能
\"\"\"

import os
import sys
import logging
import subprocess
from datetime import datetime

# 添加当前目录到Python路径
sys.path.append('.')

# 导入直接的日志模块
from src.utils.direct_logger import get_module_logger, init_log_directories

def test_logging():
    \"\"\"测试基本日志功能\"\"\"
    # 初始化日志目录
    init_log_directories()
    
    # 获取测试日志记录器
    logger = get_module_logger("test_logging")
    
    # 记录不同级别的日志
    logger.debug("这是一条DEBUG级别的日志消息")
    logger.info("这是一条INFO级别的日志消息")
    logger.warning("这是一条WARNING级别的日志消息")
    logger.error("这是一条ERROR级别的日志消息")
    logger.critical("这是一条CRITICAL级别的日志消息")
    
    # 记录中文日志
    logger.info("这是一条中文日志信息")
    logger.info("测试特殊字符: !@#$%^&*()_+-={}[]|\\:;\"'<>,.?/~`")
    logger.info("测试Emoji: 😀 🎉 🚀 🔥 👍")
    
    print("基本日志测试完成")

def test_module_loggers():
    \"\"\"测试各模块的日志记录器\"\"\"
    # 模块列表
    modules = [
        "token_manager",
        "token_storage",
        "futures_position",
        "futures_order",
        "futures_market_price",
        "futures_trading_advanced",
        "locust",
        "main"
    ]
    
    # 记录测试日志
    for module_name in modules:
        # 获取模块日志记录器
        module_logger = get_module_logger(module_name)
        
        # 记录测试日志
        module_logger.debug(f"{module_name} - 这是一条DEBUG级别的测试日志消息")
        module_logger.info(f"{module_name} - 这是一条INFO级别的测试日志消息")
        module_logger.warning(f"{module_name} - 这是一条WARNING级别的测试日志消息")
        module_logger.error(f"{module_name} - 这是一条ERROR级别的测试日志消息")
        
        print(f"已为模块 {module_name} 记录测试日志")

def test_fatigue_test():
    \"\"\"测试疲劳测试的日志记录\"\"\"
    # 运行疲劳测试
    cmd = ["python", "run_simple.py", "--mode", "fatigue", "--users", "1", "--spawn-rate", "1", "--run-time", "3s"]
    
    print(f"运行命令: {' '.join(cmd)}")
    
    # 执行命令
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    stdout, stderr = process.communicate()
    
    # 打印输出
    if stdout:
        print("标准输出:")
        print(stdout)
    
    if stderr:
        print("标准错误:")
        print(stderr)
    
    print(f"命令执行完成，退出码: {process.returncode}")

def check_log_files():
    \"\"\"检查日志文件\"\"\"
    log_dir = "runtime_logs"
    
    print(f"检查日志目录: {log_dir}")
    
    # 遍历日志目录
    for root, dirs, files in os.walk(log_dir):
        for file in files:
            if file.endswith(".log"):
                file_path = os.path.join(root, file)
                file_size = os.path.getsize(file_path)
                print(f"日志文件: {file_path}, 大小: {file_size} 字节")
                
                # 如果文件不为空，显示前几行内容
                if file_size > 0:
                    print("  文件内容预览:")
                    with open(file_path, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        for i, line in enumerate(lines[:5]):
                            print(f"  {i+1}: {line.strip()}")
                        if len(lines) > 5:
                            print(f"  ... 共 {len(lines)} 行")

def main():
    \"\"\"主函数\"\"\"
    print("开始测试修复后的日志功能...")
    
    # 测试基本日志功能
    print("\\n=== 测试基本日志功能 ===")
    test_logging()
    
    # 测试各模块的日志记录器
    print("\\n=== 测试各模块的日志记录器 ===")
    test_module_loggers()
    
    # 测试疲劳测试的日志记录
    print("\\n=== 测试疲劳测试的日志记录 ===")
    test_fatigue_test()
    
    # 检查日志文件
    print("\\n=== 检查日志文件 ===")
    check_log_files()
    
    print("\\n所有测试完成")

if __name__ == "__main__":
    main()
"""
    
    # 写入文件
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info(f"创建了测试脚本: {file_path}")

def main():
    """主函数"""
    logger.info("开始修复日志记录系统...")
    
    # 创建日志目录结构
    create_log_directories()
    
    # 创建直接的日志模块
    create_direct_logger_module()
    
    # 创建Locust事件日志记录器
    create_locust_event_logger()
    
    # 修复run_simple.py脚本中的日志初始化
    fix_run_simple()
    
    # 更新futures_trading_advanced.py脚本中的日志初始化
    update_futures_trading_advanced()
    
    # 更新API模块中的日志初始化
    update_api_modules()
    
    # 更新工具模块中的日志初始化
    update_utils_modules()
    
    # 创建测试脚本
    create_test_script()
    
    logger.info("日志记录系统修复完成")
    logger.info("请运行 python test_fixed_logging.py 测试修复后的日志功能")

if __name__ == "__main__":
    main()
