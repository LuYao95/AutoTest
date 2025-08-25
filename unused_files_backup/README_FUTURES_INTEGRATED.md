# 期货交易性能测试工具

## 功能概述

本工具用于对期货交易系统进行性能测试，支持以下功能：

1. **用户登录与Token管理**
   - 批量用户登录
   - Token自动刷新
   - Token池共享

2. **行情数据获取**
   - 从配置文件读取期货标的
   - 获取期货实时行情价格
   - 提取关键价格信息

3. **交易操作**
   - 下单（限价单、市价单）
   - 撤单
   - 获取持仓信息
   - 平仓

4. **性能测试**
   - 并发测试：短时间内高并发请求
   - 疲劳测试：长时间持续负载
   - 详细的性能指标报告

## 文件结构

- `futures_symbols.json` - 期货标的配置文件
- `futures_market_price.py` - 行情价格获取工具
- `futures_order.py` - 期货下单、撤单、平仓工具
- `futures_trading_test_integrated.py` - 集成测试脚本
- `market_price_response_example.json` - 行情响应数据示例
- `user_credentials.json` - 用户凭证配置文件（自动创建）

## 使用方法

### 1. 安装依赖

```bash
pip install locust requests
```

### 2. 配置期货标的

编辑 `futures_symbols.json` 文件，配置需要测试的期货标的：

```json
{
  "symbols": [
    "GC2512",
    "SI2512",
    "CL2512"
  ],
  "default_symbol": "GC2512"
}
```

### 3. 配置用户凭证

创建 `user_credentials.json` 文件，配置测试用户：

```json
[
  {
    "id": 1001,
    "email": "user1@example.com",
    "password": "password1"
  },
  {
    "id": 1002,
    "email": "user2@example.com",
    "password": "password2"
  }
]
```

### 4. 运行测试

#### 并发测试

```bash
python futures_trading_test_integrated.py --users 100 --spawn-rate 10 --run-time 5m --type concurrent
```

#### 疲劳测试

```bash
python futures_trading_test_integrated.py --users 50 --spawn-rate 5 --run-time 1h --type fatigue
```

### 参数说明

- `--host` - API主机地址，默认为 `http://192.168.110.190:32035`
- `--users` - 并发用户数，默认为 10
- `--spawn-rate` - 每秒增加的用户数，默认为 1
- `--run-time` - 测试运行时间，如 `1m`、`5m`、`1h`，默认为 `1m`
- `--type` - 测试类型，`concurrent`（并发测试）或 `fatigue`（疲劳测试），默认为 `concurrent`

## 测试流程

1. **批量登录阶段**
   - 系统首先批量登录所有配置的用户
   - 将获取的Token存入Token管理器

2. **统一测试阶段**
   - Locust启动指定数量的虚拟用户
   - 每个用户从Token池获取一个Token
   - 执行行情查询、下单、撤单、查询持仓、平仓等操作

3. **结果分析**
   - 测试完成后生成HTML报告
   - 包含响应时间、RPS、错误率等指标

## 性能指标

测试报告包含以下关键指标：

- **响应时间** - 各操作的响应时间分布（最小、最大、平均、中位数、90%、95%、99%）
- **请求率** - 每秒请求数（RPS）
- **错误率** - 请求失败比例
- **并发用户** - 测试过程中的并发用户数变化

## 注意事项

1. 测试前确保API服务器可访问
2. 配置足够数量的测试用户，避免Token复用过多
3. 疲劳测试时，注意设置合理的用户数和运行时间
4. 测试结束后检查报告中的错误信息
5. 生产环境测试前，建议先在测试环境验证脚本正确性
