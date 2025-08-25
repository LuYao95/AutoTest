# 日志系统使用说明

## 概述

本文档介绍了性能测试框架中的日志系统，包括其架构、配置方法和使用指南。日志系统经过优化，支持中文字符显示、日志轮转、多级日志级别和多种输出格式。

## 日志系统架构

日志系统主要由以下组件构成：

1. **核心日志模块**：`src/utils/direct_logger.py`
   - 提供统一的日志配置和初始化功能
   - 支持文件和控制台输出
   - 支持日志轮转（按大小或按时间）
   - 支持UTF-8编码，确保中文正常显示

2. **日志目录结构**：
   ```
   runtime_logs/
   ├── main.log                # 主程序日志
   ├── test_logging.log        # 测试日志
   ├── chinese_test.log        # 中文测试日志
   ├── api/                    # API相关日志
   │   ├── futures_market.log
   │   ├── futures_order.log
   │   └── futures_position.log
   ├── core/                   # 核心功能日志
   │   └── futures_trading.log
   ├── test/                   # 测试相关日志
   │   └── locust.log
   └── utils/                  # 工具类日志
       ├── token_manager.log
       └── token_storage.log
   ```

## 日志级别

系统支持以下日志级别，按严重程度递增排序：

1. **DEBUG**：详细的调试信息，包括请求/响应数据
2. **INFO**：一般信息，如操作成功、状态变化
3. **WARNING**：警告信息，可能的问题但不影响主要功能
4. **ERROR**：错误信息，功能无法正常工作
5. **CRITICAL**：严重错误，可能导致程序崩溃

## 使用方法

### 在模块中使用日志

```python
# 导入日志模块
from src.utils.direct_logger import get_module_logger

# 获取模块的日志记录器
logger = get_module_logger("module_name")

# 记录不同级别的日志
logger.debug("这是一条调试信息")
logger.info("这是一条信息")
logger.warning("这是一条警告")
logger.error("这是一条错误信息")
logger.critical("这是一条严重错误信息")
```

### 在新模块中添加日志支持

如果需要在新模块中添加日志支持，只需按照以下步骤操作：

1. 导入日志模块：
   ```python
   from src.utils.direct_logger import get_module_logger
   ```

2. 创建日志记录器：
   ```python
   logger = get_module_logger("new_module_name")
   ```

3. 使用日志记录器记录日志：
   ```python
   logger.info("这是一条信息")
   ```

### 日志配置

日志系统的配置在 `src/utils/direct_logger.py` 文件中定义。主要配置项包括：

- **日志文件路径**：定义在 `MODULE_LOG_FILES` 字典中
- **日志级别**：默认为 `DEBUG`，可以根据需要调整
- **日志轮转**：支持按大小轮转（`RotatingFileHandler`）和按时间轮转（`TimedRotatingFileHandler`）

如果需要修改配置，可以编辑 `src/utils/direct_logger.py` 文件中的相关参数。

## 日志轮转

日志系统支持两种轮转方式：

1. **按大小轮转**：当日志文件达到指定大小时，创建新的日志文件
   - 默认大小限制：10MB
   - 默认备份数量：5个

2. **按时间轮转**：按照指定的时间间隔创建新的日志文件
   - 默认轮转时间：每天午夜
   - 默认备份数量：7个

## 中文支持

日志系统已经优化，支持中文字符的正确显示。所有日志文件都使用UTF-8编码，并添加了BOM标记，确保在Windows环境下也能正确显示中文。

## 故障排除

如果遇到日志相关问题，可以尝试以下解决方法：

1. **日志文件不存在**：
   - 确认日志目录是否存在，如果不存在，系统会自动创建
   - 检查程序是否有写入权限

2. **中文显示乱码**：
   - 使用UTF-8编码查看日志文件：`Get-Content -Path path\to\log.log -Encoding UTF8`
   - 运行 `fix_chinese_encoding.py` 脚本修复编码问题

3. **日志未写入文件**：
   - 确认程序中是否正确调用了 `get_module_logger` 函数
   - 检查日志级别是否设置正确

## 示例

### 记录API请求和响应

```python
def call_api(url, headers, data):
    logger.info(f"请求URL: {url}")
    logger.debug(f"请求头: {headers}")
    logger.debug(f"请求体: {data}")
    
    response = requests.post(url, headers=headers, json=data)
    
    logger.debug(f"响应状态码: {response.status_code}")
    logger.debug(f"响应头: {response.headers}")
    logger.debug(f"响应体: {response.text}")
    
    if response.status_code == 200:
        logger.info("API请求成功")
    else:
        logger.error(f"API请求失败: {response.text}")
    
    return response
```

### 记录性能指标

```python
def measure_performance(func, *args, **kwargs):
    start_time = time.time()
    result = func(*args, **kwargs)
    end_time = time.time()
    
    execution_time = end_time - start_time
    logger.info(f"函数 {func.__name__} 执行时间: {execution_time:.3f} 秒")
    
    return result
```

## 最佳实践

1. **合理使用日志级别**：
   - DEBUG：用于详细的调试信息，如请求/响应数据
   - INFO：用于一般信息，如操作成功、状态变化
   - WARNING：用于警告信息，可能的问题但不影响主要功能
   - ERROR：用于错误信息，功能无法正常工作
   - CRITICAL：用于严重错误，可能导致程序崩溃

2. **记录有用的上下文**：
   - 记录操作的关键参数和结果
   - 记录错误的详细信息，包括异常堆栈
   - 记录重要的系统状态变化

3. **避免记录敏感信息**：
   - 不要记录密码、令牌等敏感信息
   - 必要时对敏感信息进行脱敏处理

4. **定期清理旧日志**：
   - 利用日志轮转功能自动管理日志文件
   - 定期清理不再需要的旧日志文件

## 结语

日志系统是性能测试框架的重要组成部分，提供了详细的运行信息和错误诊断能力。通过合理使用日志功能，可以更好地理解系统行为，快速定位和解决问题。
