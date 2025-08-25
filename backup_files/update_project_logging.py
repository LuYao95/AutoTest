"""
更新项目中的日志配置，集成新的日志功能
"""

import os
import sys
import re
import logging
import shutil
from datetime import datetime

# 添加当前目录到Python路径
sys.path.append('.')

# 导入日志配置模块
from src.utils.logger_config import get_logger, init_logging

# 初始化日志配置
init_logging(level=logging.DEBUG)

# 获取日志记录器
logger = get_logger(__name__)

def backup_file(file_path):
    """
    备份文件
    
    参数:
    - file_path: 文件路径
    
    返回:
    - 备份文件路径
    """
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

def update_run_script(file_path):
    """
    更新运行脚本的日志配置
    
    参数:
    - file_path: 脚本文件路径
    
    返回:
    - 是否更新成功
    """
    if not os.path.exists(file_path):
        logger.warning(f"文件不存在: {file_path}")
        return False
    
    # 备份文件
    backup_file(file_path)
    
    try:
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查是否已经导入了logger_config
        if "from src.utils.logger_config import" in content:
            logger.info(f"文件已经导入了logger_config: {file_path}")
            return False
        
        # 替换日志配置
        new_content = re.sub(
            r'logging\.basicConfig\([^)]*\)',
            '# 使用统一日志配置\nfrom src.utils.logger_config import init_logging, get_logger\n\n# 初始化日志配置\ninit_logging(level=logging.INFO)\n\n# 获取日志记录器\nlogger = get_logger(__name__)',
            content
        )
        
        # 替换logger = logging.getLogger(__name__)
        new_content = re.sub(
            r'logger\s*=\s*logging\.getLogger\([^)]*\)',
            '# 已由logger_config导入\n# logger = logging.getLogger(__name__)',
            new_content
        )
        
        # 写入文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        logger.info(f"更新了文件中的日志配置: {file_path}")
        return True
    except Exception as e:
        logger.error(f"更新文件 {file_path} 时出错: {e}")
        return False

def update_module_file(file_path):
    """
    更新模块文件的日志配置
    
    参数:
    - file_path: 模块文件路径
    
    返回:
    - 是否更新成功
    """
    if not os.path.exists(file_path):
        logger.warning(f"文件不存在: {file_path}")
        return False
    
    # 备份文件
    backup_file(file_path)
    
    try:
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查是否已经导入了logger_config
        if "from src.utils.logger_config import" in content:
            logger.info(f"文件已经导入了logger_config: {file_path}")
            return False
        
        # 检查是否有导入logging模块
        if "import logging" not in content:
            logger.info(f"文件没有导入logging模块，无需更新: {file_path}")
            return False
        
        # 替换日志配置
        new_content = re.sub(
            r'import logging',
            'import logging\nfrom src.utils.logger_config import get_logger',
            content
        )
        
        # 替换logger = logging.getLogger(__name__)
        new_content = re.sub(
            r'logger\s*=\s*logging\.getLogger\([^)]*\)',
            'logger = get_logger(__name__)',
            new_content
        )
        
        # 写入文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        logger.info(f"更新了文件中的日志配置: {file_path}")
        return True
    except Exception as e:
        logger.error(f"更新文件 {file_path} 时出错: {e}")
        return False

def update_project_files():
    """更新项目中的所有Python文件"""
    # 需要更新的运行脚本
    run_scripts = [
        "run_simple.py",
        "run_advanced_test.py",
        "run_futures_test.py",
        "run_fatigue_test.py"
    ]
    
    # 更新运行脚本
    for script in run_scripts:
        if os.path.exists(script):
            update_run_script(script)
    
    # 更新模块文件
    module_dirs = [
        "src/api",
        "src/core",
        "src/utils"
    ]
    
    for module_dir in module_dirs:
        if not os.path.exists(module_dir):
            logger.warning(f"目录不存在: {module_dir}")
            continue
        
        for root, dirs, files in os.walk(module_dir):
            for file in files:
                if file.endswith(".py"):
                    file_path = os.path.join(root, file)
                    update_module_file(file_path)

def create_log_cleanup_script():
    """创建日志清理脚本"""
    script_path = "cleanup_logs.py"
    
    # 备份文件
    if os.path.exists(script_path):
        backup_file(script_path)
    
    script_content = """#!/usr/bin/env python
# -*- coding: utf-8 -*-
\"\"\"
日志清理脚本
\"\"\"

import os
import sys
import argparse
from datetime import datetime, timedelta

# 添加当前目录到Python路径
sys.path.append('.')

# 导入日志清理工具
from src.utils.log_cleanup import clean_logs

def main():
    \"\"\"主函数\"\"\"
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
"""
    
    with open(script_path, 'w', encoding='utf-8') as f:
        f.write(script_content)
    
    logger.info(f"创建了日志清理脚本: {script_path}")

def create_log_config_documentation():
    """创建日志配置文档"""
    doc_path = "日志系统使用指南.md"
    
    # 备份文件
    if os.path.exists(doc_path):
        backup_file(doc_path)
    
    doc_content = """# 日志系统使用指南

## 概述

本项目使用了增强的日志系统，具有以下特点：

1. **统一配置**：集中管理所有模块的日志配置
2. **按模块分离**：每个模块的日志记录到单独的文件中
3. **日志轮转**：支持按大小和按天轮转日志文件
4. **多种格式**：支持普通文本、彩色输出和JSON格式
5. **中文支持**：正确处理中文和特殊字符
6. **自动清理**：提供日志清理工具，可以定期清理旧日志

## 目录结构

```
logs/
  ├── token_manager.log      # 令牌管理器日志
  ├── token_storage.log      # 令牌存储日志
  ├── futures_position.log   # 期货持仓管理日志
  ├── futures_order.log      # 期货订单管理日志
  ├── futures_market.log     # 期货市场价格日志
  └── futures_trading_advanced.log  # 期货交易高级功能日志
```

## 基本用法

### 在模块中使用日志

```python
# 导入日志配置模块
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)

# 记录不同级别的日志
logger.debug("这是一条调试信息")
logger.info("这是一条一般信息")
logger.warning("这是一条警告信息")
logger.error("这是一条错误信息")
logger.critical("这是一条严重错误信息")
```

### 在主程序中初始化日志配置

```python
# 导入日志配置模块
from src.utils.logger_config import init_logging
import logging

# 初始化日志配置
init_logging(level=logging.DEBUG)
```

## 高级功能

### 日志轮转

日志系统支持两种轮转方式：

1. **按大小轮转**：当日志文件超过指定大小时，自动创建新的日志文件
2. **按天轮转**：每天自动创建新的日志文件

默认配置如下：

```python
# 按大小轮转的模块
"token_manager": {
    "file": "logs/token_manager.log", 
    "level": logging.DEBUG,
    "rotation": "size"  # 按大小轮转
},

# 按天轮转的模块
"futures_trading_advanced": {
    "file": "logs/futures_trading_advanced.log", 
    "level": logging.DEBUG,
    "rotation": "daily"  # 按天轮转
}
```

### 日志清理

使用`cleanup_logs.py`脚本清理旧的日志文件：

```bash
# 清理7天前的日志文件
python cleanup_logs.py

# 保留最近30天的日志文件
python cleanup_logs.py --keep-days 30

# 演习模式，不实际删除文件
python cleanup_logs.py --dry-run

# 归档而不是删除旧日志
python cleanup_logs.py --archive --archive-dir logs/archive
```

### 彩色日志输出

控制台输出使用彩色格式，方便区分不同级别的日志：

- DEBUG: 蓝色
- INFO: 绿色
- WARNING: 黄色
- ERROR: 红色
- CRITICAL: 红色加粗

### JSON格式日志

可以配置将日志输出为JSON格式，方便后续处理：

```python
from src.utils.log_formatter import JsonFormatter

# 创建文件处理器
file_handler = logging.FileHandler("logs/app.log", encoding='utf-8')

# 设置JSON格式化器
file_handler.setFormatter(JsonFormatter())

# 添加处理器到记录器
logger.addHandler(file_handler)
```

JSON格式的日志包含以下字段：

- timestamp: 时间戳
- level: 日志级别
- logger: 日志记录器名称
- message: 日志消息
- module: 模块名
- function: 函数名
- line: 行号
- process_id: 进程ID
- thread_id: 线程ID
- thread_name: 线程名称
- exception: 异常信息（如果有）

### 请求响应日志

记录API请求和响应的详细信息：

```python
from src.utils.log_formatter import log_request_response

# 记录请求和响应
log_request_response(
    logger,
    logging.INFO,
    "API请求成功",
    request={
        'method': 'GET',
        'url': 'https://api.example.com',
        'headers': {'User-Agent': 'python-requests/2.28.1'}
    },
    response={
        'status_code': 200,
        'headers': {'Content-Type': 'application/json'},
        'body': '{"success": true}'
    }
)
```

## 配置说明

日志配置在`src/utils/logger_config.py`文件中，可以根据需要修改：

- 修改日志级别
- 修改日志文件路径
- 修改轮转策略
- 修改格式化器

## 最佳实践

1. **使用适当的日志级别**：
   - DEBUG: 详细的调试信息，仅在开发环境使用
   - INFO: 一般信息，记录程序的正常运行状态
   - WARNING: 警告信息，可能的问题但不影响程序运行
   - ERROR: 错误信息，程序运行出错但可以继续
   - CRITICAL: 严重错误，程序无法继续运行

2. **结构化日志信息**：日志信息应该清晰、简洁，包含必要的上下文信息

3. **定期清理日志文件**：使用`cleanup_logs.py`脚本定期清理旧的日志文件

4. **记录异常信息**：使用`logger.exception()`记录异常信息，它会自动包含堆栈跟踪

5. **记录请求响应信息**：使用`log_request_response()`记录API请求和响应的详细信息
"""
    
    with open(doc_path, 'w', encoding='utf-8') as f:
        f.write(doc_content)
    
    logger.info(f"创建了日志配置文档: {doc_path}")

def main():
    """主函数"""
    logger.info("开始更新项目中的日志配置...")
    
    # 更新项目文件
    update_project_files()
    
    # 创建日志清理脚本
    create_log_cleanup_script()
    
    # 创建日志配置文档
    create_log_config_documentation()
    
    logger.info("更新完成")

if __name__ == "__main__":
    main()
