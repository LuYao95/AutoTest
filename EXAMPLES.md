# Python HTTP性能测试工具使用示例

本文档提供了一系列使用示例，帮助您快速上手Python HTTP性能测试工具。

## 目录

1. [基本测试示例](#基本测试示例)
2. [并发测试示例](#并发测试示例)
3. [疲劳测试示例](#疲劳测试示例)
4. [错误分析示例](#错误分析示例)
5. [自定义场景示例](#自定义场景示例)
6. [本地API测试示例](#本地API测试示例)

## 基本测试示例

### 运行基本HTTP测试

```bash
# 启动Locust Web界面
locust -f locustfile.py --host https://example.com
```

然后在浏览器中访问`http://localhost:8089`，设置用户数和生成速率，启动测试。

### 命令行运行测试

```bash
# 无界面模式运行测试
locust -f locustfile.py --host https://example.com --users 50 --spawn-rate 5 --run-time 1m --headless --html results/report.html
```

## 并发测试示例

### 运行快速突发负载测试

```bash
# 使用run_scenario.py运行预定义场景
python run_scenario.py --scenario quick_spike --host https://example.com
```

### 运行阶梯负载测试

```bash
python run_scenario.py --scenario step_load_test --host https://example.com
```

### 运行预定义的并发测试

```bash
# 使用run_concurrent_test.py运行配置文件中定义的并发测试
python run_concurrent_test.py
```

## 疲劳测试示例

### 运行短时间疲劳测试（测试用）

```bash
# 运行30分钟的疲劳测试
python fatigue_test.py --host https://example.com --users 10 --duration 0.5 --interval 1
```

### 运行长时间疲劳测试

```bash
# 运行8小时的疲劳测试
python fatigue_test.py --host https://example.com --users 20 --duration 8 --interval 5
```

### 运行预定义的疲劳测试

```bash
# 使用run_fatigue_test.py运行配置文件中定义的疲劳测试
python run_fatigue_test.py
```

## 错误分析示例

### 分析最新的测试结果

```bash
# 分析最新的错误数据
python error_analyzer.py
```

### 分析指定的错误文件

```bash
# 分析特定的错误文件
python error_analyzer.py --error-file results/concurrent_test_20230615_123456_failures.csv
```

### 分析测试统计数据

```bash
# 分析并发测试结果
python analyze_results.py --type concurrent

# 分析疲劳测试结果
python analyze_results.py --type fatigue

# 分析特定的结果文件
python analyze_results.py --file results/fatigue_test_stats_20230615_123456.csv
```

## 自定义场景示例

### 自定义测试参数

```bash
# 运行自定义测试
python custom_test.py --host https://example.com --users 30 --spawn-rate 3 --run-time 3m --name api_test
```

### 自定义Locust文件

创建一个名为`my_locustfile.py`的文件：

```python
from locust import HttpUser, task, between

class MyUser(HttpUser):
    wait_time = between(1, 3)
    
    @task
    def get_homepage(self):
        self.client.get("/")
    
    @task(3)
    def get_api(self):
        self.client.get("/api/data")
```

运行自定义Locust文件：

```bash
python custom_test.py --host https://example.com --locustfile my_locustfile.py
```

## 本地API测试示例

### 启动示例API服务器

```bash
# 在一个终端中启动API服务器
python example_api.py
```

### 测试本地API

```bash
# 在另一个终端中运行测试
python test_example_api.py
```

### 测试特定端点

创建一个名为`api_test.py`的文件：

```python
from locust import HttpUser, task, between

class ApiUser(HttpUser):
    wait_time = between(1, 2)
    
    @task
    def get_users(self):
        with self.client.get("/api/users", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Failed with status code: {response.status_code}")
    
    @task
    def get_health(self):
        self.client.get("/api/health")
```

运行测试：

```bash
locust -f api_test.py --host http://localhost:5000
```

### 测试慢速端点

```bash
# 使用自定义测试脚本测试慢速端点
python custom_test.py --host http://localhost:5000 --users 5 --spawn-rate 1 --run-time 30s --name slow_test
```

然后查看结果：

```bash
python analyze_results.py --file results/slow_test_stats_*.csv
```

## 综合测试示例

### 完整测试流程

```bash
# 1. 启动示例API服务器
python example_api.py

# 在另一个终端中:

# 2. 运行快速并发测试
python run_scenario.py --scenario quick_spike --host http://localhost:5000

# 3. 分析错误
python error_analyzer.py

# 4. 运行短时间疲劳测试
python fatigue_test.py --host http://localhost:5000 --users 10 --duration 0.1 --interval 1

# 5. 分析结果
python analyze_results.py
```

### 生产环境测试建议

1. 先在非生产环境进行测试
2. 从低负载开始，逐步增加
3. 监控服务器资源使用情况
4. 保存所有测试结果用于比较
5. 定期进行基准测试，跟踪性能变化

```bash
# 阶段1: 基准测试
python run_scenario.py --scenario moderate_load --host https://staging.example.com

# 阶段2: 压力测试
python run_scenario.py --scenario ramp_up_test --host https://staging.example.com

# 阶段3: 疲劳测试
python fatigue_test.py --host https://staging.example.com --users 20 --duration 2 --interval 5

# 阶段4: 分析结果
python error_analyzer.py
python analyze_results.py
```
