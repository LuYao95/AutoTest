# 期货交易性能测试工具（优化版）

基于Locust的期货交易性能测试工具，支持模拟大量用户登录、下单和平仓操作，包含全局token管理、token自动刷新和完整请求头处理。

## 功能特点

- **全局Token管理**：使用全局token池，避免频繁登录
- **Token自动刷新**：检测并自动刷新即将过期的token
- **完整请求头**：包含所有必要的HTTP请求头字段
- **用户登录**：模拟用户登录并获取认证token
- **期货下单**：模拟用户下期货标的订单
- **平仓操作**：模拟用户平掉期货标的持仓
- **持仓查询**：查询用户当前持仓
- **订单查询**：查询用户历史订单
- **并发测试**：模拟大量用户同时操作
- **疲劳测试**：长时间持续运行测试系统稳定性
- **详细报告**：生成HTML报告、CSV数据文件和测试摘要
- **错误分析**：分析并展示测试中的错误数据

## 安装

1. 安装依赖：
```bash
pip install -r requirements.txt
```

## 使用方法

### 运行并发测试

```bash
python run_futures_test_optimized.py --host https://api.example.com --users 50 --spawn-rate 10 --run-time 5m --type concurrent
```

### 运行疲劳测试

```bash
python run_futures_test_optimized.py --host https://api.example.com --users 20 --spawn-rate 5 --run-time 2h --type fatigue
```

### 使用Web界面

```bash
locust -f futures_trading_test_optimized.py --host https://api.example.com
```

然后在浏览器中访问`http://localhost:8089`配置并启动测试。

## 优化特性

### 1. 全局Token管理器

实现了`TokenManager`类，负责token的获取、存储和刷新：

```python
# 全局Token管理器
class TokenManager:
    def __init__(self):
        self.tokens = {}  # 用户ID -> token信息
        self.lock = threading.RLock()  # 线程安全锁
        self.token_queue = queue.Queue()  # token队列，用于共享
    
    def get_or_refresh_token(self, client, username=None, password=None):
        # 获取或刷新token，避免重复登录
        # ...
```

### 2. Token自动刷新机制

在每次请求前检查token是否即将过期，并自动刷新：

```python
def check_and_refresh_token_if_needed(self):
    # 检查token是否即将过期
    token_info = self.user.token_info
    exp_time = token_info.get('exp', 0)
    current_time = int(datetime.now().timestamp())
    
    # 如果token还有不到5分钟过期，刷新token
    if exp_time <= current_time + 300:  # 5分钟 = 300秒
        logger.info("Token即将过期，尝试刷新")
        # ...
```

### 3. 完整请求头处理

构建包含所有必要字段的请求头：

```python
def get_headers(self):
    current_time = int(datetime.now().timestamp() * 1000)
    
    headers = {
        "Content-Type": "application/json; charset=UTF-8",
        "Accept": "*/*",
        "AppVersionName": "2.8.700",
        "byplatform": "android",
        "Machine": "samsung-SM-S9010,14,o",
        "timestamp": str(current_time),
        "User-Agent": "android(14)"
    }
    
    # 添加认证信息
    if hasattr(self.user, 'token_info') and self.user.token_info:
        token_info = self.user.token_info
        headers["Authorization"] = token_info.get('authorization', '')
        headers["device-id"] = token_info.get('device_id', '')
        headers["device-uuid"] = token_info.get('device_uuid', '')
        headers["refresh-token"] = token_info.get('refresh_token', '')
        headers["sign"] = f"{random.randint(1000000000, 9999999999):X}"
    
    return headers
```

### 4. 详细的错误处理和日志记录

增强了错误处理和日志记录：

```python
@events.request.add_listener
def request_handler(request_type, name, response_time, response_length, exception, **kwargs):
    """请求事件监听器，记录异常请求"""
    if exception:
        error_data = {
            "request_type": request_type,
            "name": name,
            "response_time": response_time,
            "exception": str(exception),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
        }
        # ...
```

### 5. 测试摘要生成

自动生成测试摘要报告：

```python
def generate_summary(csv_prefix, html_report, log_file, test_type, host, users, spawn_rate, run_time):
    """生成测试摘要"""
    # 读取统计数据
    stats_file = f"{csv_prefix}_stats.csv"
    if os.path.exists(stats_file):
        import pandas as pd
        stats_df = pd.read_csv(stats_file)
        # ...
```

## 测试流程

1. **Token管理初始化**：创建全局token管理器
2. **用户登录**：用户登录获取token，或从token池获取已有token
3. **请求前检查**：每次请求前检查token是否即将过期，需要时自动刷新
4. **执行测试任务**：下单、平仓、查询持仓和订单
5. **结果分析**：生成测试报告和摘要

## 注意事项

1. **安全性**：
   - 测试用户应是专门用于测试的账户，不要使用生产环境的真实用户
   - 确保测试环境与生产环境隔离

2. **限制**：
   - 注意API的访问频率限制，避免被封禁
   - 大量并发测试可能会对系统造成压力，谨慎使用

3. **数据清理**：
   - 测试完成后，可能需要清理测试过程中创建的订单和持仓
