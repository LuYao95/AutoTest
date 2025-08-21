# Python HTTP性能测试工具使用指南

本文档提供了使用Python HTTP性能测试工具的详细说明，包括安装、配置、运行测试和分析结果。

## 目录

1. [环境准备](#环境准备)
2. [项目结构](#项目结构)
3. [基本使用](#基本使用)
4. [并发测试](#并发测试)
5. [疲劳测试](#疲劳测试)
6. [错误分析](#错误分析)
7. [自定义测试](#自定义测试)
8. [本地测试](#本地测试)
9. [常见问题](#常见问题)

## 环境准备

### 系统要求

- Python 3.7+
- pip 包管理器

### 安装依赖

```bash
pip install -r requirements.txt
```

## 项目结构

```
performance/
├── requirements.txt       # 依赖包列表
├── config.py              # 配置文件
├── locustfile.py          # Locust测试脚本
├── run_concurrent_test.py # 并发测试启动脚本
├── run_fatigue_test.py    # 疲劳测试启动脚本
├── concurrent_test_scenarios.py # 并发测试场景定义
├── fatigue_test.py        # 疲劳测试实现
├── run_scenario.py        # 测试场景运行脚本
├── error_analyzer.py      # 错误分析工具
├── example_api.py         # 示例API服务器
├── test_example_api.py    # 示例API测试脚本
├── analyze_results.py     # 结果分析脚本
├── custom_test.py         # 自定义测试脚本
├── README.md              # 项目说明
└── results/               # 测试结果目录
```

## 基本使用

### 修改配置

首先，编辑`config.py`文件，设置测试目标和参数：

```python
# 测试目标配置
TARGET_HOST = "https://your-api-server.com"  # 替换为实际的目标主机

# 并发测试配置
CONCURRENT_TEST = {
    "users": 100,           # 并发用户数
    "spawn_rate": 10,       # 每秒启动的用户数
    "run_time": "5m",       # 运行时间
    "host": TARGET_HOST,
}

# 疲劳测试配置
FATIGUE_TEST = {
    "users": 20,            # 并发用户数
    "spawn_rate": 2,        # 每秒启动的用户数
    "run_time": "2h",       # 运行时间
    "host": TARGET_HOST,
}
```

### 自定义测试逻辑

修改`locustfile.py`中的测试任务，根据实际API调用需求：

```python
@task(3)
def get_endpoint(self):
    """测试GET请求的任务"""
    # 添加自定义请求参数
    params = {"param1": "value1", "param2": "value2"}
    
    with self.client.get("/your/api/path", params=params, catch_response=True) as response:
        # 验证响应
        if response.status_code == 200:
            response.success()
        else:
            response.failure(f"请求失败: 状态码 {response.status_code}")
```

## 并发测试

### 运行预定义的并发测试

```bash
python run_concurrent_test.py
```

### 运行自定义场景

```bash
python run_scenario.py --scenario quick_spike --host https://your-api-server.com
```

### 查看可用场景

```bash
python run_scenario.py --list
```

### 可用的并发测试场景

- `quick_spike`: 快速突发负载测试，短时间内大量用户并发访问
- `moderate_load`: 中等负载测试，维持稳定的并发用户数
- `ramp_up_test`: 逐步增加负载测试，模拟用户数逐渐增加的场景
- `step_load_test`: 阶梯负载测试，按步骤增加用户数

## 疲劳测试

### 运行预定义的疲劳测试

```bash
python run_fatigue_test.py
```

### 运行自定义疲劳测试

```bash
python fatigue_test.py --host https://your-api-server.com --users 20 --duration 4.5 --interval 10
```

参数说明：
- `--host`: 目标主机URL
- `--users`: 并发用户数
- `--duration`: 测试持续时间(小时)
- `--interval`: 资源检查间隔(分钟)

## 错误分析

### 分析最新的测试结果

```bash
python error_analyzer.py
```

### 分析指定的错误文件

```bash
python error_analyzer.py --error-file results/your_test_failures.csv --custom-error-file results/your_error_responses.csv
```

### 分析测试统计数据

```bash
python analyze_results.py --type concurrent  # 分析最新的并发测试结果
python analyze_results.py --type fatigue     # 分析最新的疲劳测试结果
```

## 自定义测试

### 运行自定义测试

```bash
python custom_test.py --host https://your-api-server.com --users 50 --spawn-rate 5 --run-time 10m --name custom_test
```

参数说明：
- `--host`: 目标主机URL
- `--users`: 并发用户数
- `--spawn-rate`: 每秒生成的用户数
- `--run-time`: 运行时间，格式: 30s, 5m, 1h
- `--name`: 测试名称

## 本地测试

### 启动示例API服务器

```bash
python example_api.py
```

### 测试示例API

```bash
python test_example_api.py
```

### 使用Web界面

```bash
locust -f test_example_api.py --host http://localhost:5000
```

然后在浏览器中访问`http://localhost:8089`配置并启动测试。

## 常见问题

### 连接超时

**问题**: 测试过程中出现大量连接超时错误。

**解决方案**: 
- 检查目标服务器是否可达
- 增加请求超时设置
- 检查网络连接质量

```python
# 在locustfile.py中增加超时设置
self.client.get("/api/endpoint", timeout=10)
```

### 内存占用过高

**问题**: 测试过程中内存占用持续增长。

**解决方案**:
- 减少并发用户数
- 使用分布式模式运行测试
- 检查代码中是否有内存泄漏

### 结果文件找不到

**问题**: 运行错误分析时提示找不到结果文件。

**解决方案**:
- 确保已经运行过测试并生成了结果文件
- 检查results目录是否存在
- 使用`--error-file`参数指定具体的错误文件路径

### 请求失败率高

**问题**: 测试中出现大量请求失败。

**解决方案**:
- 检查目标服务器负载情况
- 查看服务器日志，定位错误原因
- 使用错误分析工具分析失败模式
- 调整并发用户数，避免过载
