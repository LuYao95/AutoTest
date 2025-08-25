# 期货交易性能测试框架

## 项目介绍

期货交易性能测试框架是一个基于Python的工具，用于测试期货交易系统的性能和稳定性。它支持两种测试模式：

- **性能测试模式**：短时间内高并发测试，测试系统的峰值处理能力
- **疲劳测试模式**：长时间持续测试，测试系统的稳定性和耐久性

## 特性

- 支持多用户并发测试
- 支持两种交易模式：开平仓模式(OC)和买卖模式(BS)
- 支持多环境配置（开发、测试、生产）
- 自动化的Token管理和刷新
- 详细的日志记录和错误报告
- 灵活的配置选项

## 环境配置

系统支持多环境配置，可以通过以下方式设置：

1. 环境变量：`FUTURES_TEST_ENV`（可选值：`dev`、`test`、`prod`）
2. 配置文件：`env_config.json`

### 环境配置文件

项目提供了示例配置文件 `env_config.json.example`，您可以复制并重命名为 `env_config.json`，然后根据需要修改其中的配置。

配置文件结构如下：

```json
{
  "current_env": "dev",
  "dev": {
    "api_base_urls": {
      "market": "http://192.168.110.190:32035",
      "order": "http://192.168.110.81:9080",
      "user": "http://192.168.110.81:9080",
      "position": "http://192.168.110.81:9080"
    },
    "api_hosts": {
      "market": "dev.gapi-futures-market.biya.in",
      "order": "dev.gapi-futures-order.biya.in",
      "user": "dev.gapi-user.biya.in",
      "position": "dev.gapi-futures-contract.biya.in"
    },
    "db_config": {
      "mysql": {
        "host": "192.168.110.81",
        "port": 13306,
        "database": "wallet_depot",
        "user": "root",
        "password": "biya1234"
      },
      "redis": {
        "host": "192.168.110.81",
        "port": 16379,
        "password": "biya1234",
        "db": 15
      }
    }
  },
  "test": {
    // 测试环境配置
  },
  "prod": {
    // 生产环境配置
  }
}
```

## 用户凭证配置

系统支持两种交易模式的用户凭证配置：

1. 开平仓模式用户凭证：`oc_user_credentials.json`
2. 买卖模式用户凭证：`bs_user_credentials.json`

凭证文件格式如下：

```json
[
  {
    "id": 23147102,
    "email": "user1@example.com",
    "password": "password1",
    "mode": "OC"
  },
  {
    "id": 23147103,
    "email": "user2@example.com",
    "password": "password2",
    "mode": "OC"
  }
]
```

## 使用方法

### 运行测试

```bash
# 运行性能测试
python run_simple.py --mode performance --users 10 --spawn-rate 2 --run-time 30s

# 运行疲劳测试
python run_simple.py --mode fatigue --users 5 --spawn-rate 1 --run-time 1h
```

### 命令行参数

- `--mode`：测试模式，可选值为 `performance`（性能测试）或 `fatigue`（疲劳测试）
- `--users`：并发用户数
- `--spawn-rate`：每秒增加的用户数
- `--run-time`：测试运行时间，如 `30s`、`5m`、`1h`
- `--host`：API主机地址（可选，默认从环境配置中读取）

## 开发指南

### 项目结构

```
├── src/
│   ├── api/            # API接口
│   │   ├── market_price.py
│   │   ├── order.py
│   │   └── position.py
│   ├── config/         # 配置文件
│   │   ├── credentials.py
│   │   ├── env_config.py
│   │   └── futures_test_config.py
│   ├── core/           # 核心功能
│   │   ├── fatigue_tasks.py
│   │   ├── trading_base.py
│   │   ├── user_tasks.py
│   │   └── users.py
│   ├── utils/          # 工具类
│   │   ├── db_connector.py
│   │   ├── encryption_util.py
│   │   ├── http_util.py
│   │   ├── login_util.py
│   │   ├── redis_util.py
│   │   ├── token_manager.py
│   │   └── token_storage.py
│   └── models/         # 数据模型
├── env_config.json     # 环境配置文件
├── oc_user_credentials.json  # 开平仓模式用户凭证
├── bs_user_credentials.json  # 买卖模式用户凭证
├── futures_symbols.json      # 期货标的配置
└── run_simple.py             # 入口脚本
```

### 切换环境

要切换到不同的环境，可以通过以下方式：

1. 修改环境变量：

```bash
# Windows
set FUTURES_TEST_ENV=test

# Linux/macOS
export FUTURES_TEST_ENV=test
```

2. 修改配置文件 `env_config.json` 中的 `current_env` 字段。

### 添加新的API

1. 在 `src/config/env_config.py` 的 `API_PATHS` 中添加新的API路径
2. 在相应的API模块中使用 `get_api_url` 和 `get_api_host` 函数获取API URL和host

示例：

```python
from src.config.env_config import get_api_url, get_api_host

# 获取API URL
url = get_api_url('market', 'market_price', query_params={
    'symbol': symbol,
    'lang': 'zh-cn',
    'language': 'zh-cn'
})

# 获取API host
headers = {
    'host': get_api_host('market')
}
```

## 注意事项

1. 请勿将敏感信息（如密码、token）提交到版本控制系统
2. 在生产环境中使用前，请确保已经进行了充分的测试
3. 请注意API调用频率，避免对目标系统造成过大压力