# 期货交易性能测试工具

基于Locust的期货交易性能测试工具，支持模拟大量用户登录、下单和平仓操作。

## 功能特点

- **用户登录**：模拟用户登录并获取认证token
- **期货下单**：模拟用户下期货标的订单
- **平仓操作**：模拟用户平掉期货标的持仓
- **持仓查询**：查询用户当前持仓
- **订单查询**：查询用户历史订单
- **并发测试**：模拟大量用户同时操作
- **疲劳测试**：长时间持续运行测试系统稳定性
- **详细报告**：生成HTML报告和CSV数据文件
- **错误分析**：分析并展示测试中的错误数据

## 安装

1. 安装依赖：
```bash
pip install -r requirements.txt
```

## 配置

编辑`futures_test_config.py`文件，修改以下配置：

- `API_HOST`：设置目标API主机地址
- `USER_CREDENTIALS`：配置测试用户的用户名和密码
- `FUTURES_SYMBOLS`：配置期货标的列表
- `CONCURRENT_TEST`：配置并发测试参数
- `FATIGUE_TEST`：配置疲劳测试参数
- `ORDER_PARAMS`：配置下单参数范围

## 使用方法

### 运行并发测试

```bash
python run_futures_test.py --host https://api.example.com --users 50 --spawn-rate 10 --run-time 5m --type concurrent
```

### 运行疲劳测试

```bash
python run_futures_test.py --host https://api.example.com --users 20 --spawn-rate 5 --run-time 2h --type fatigue
```

### 使用Web界面

```bash
locust -f futures_trading_test.py --host https://api.example.com
```

然后在浏览器中访问`http://localhost:8089`配置并启动测试。

## 测试流程

1. **用户登录**：
   - 从配置的用户凭证中随机选择用户进行登录
   - 登录成功后获取认证token
   - 将token存储在用户实例中，并放入全局token池供其他用户使用

2. **期货下单**：
   - 随机选择期货标的
   - 随机生成价格和数量
   - 随机选择买入或卖出方向
   - 发送下单请求
   - 存储订单ID供后续使用

3. **平仓操作**：
   - 随机选择期货标的
   - 发送平仓请求

4. **查询操作**：
   - 查询当前持仓
   - 查询历史订单

## 结果分析

测试结果将保存在`results`目录下：

- CSV文件：包含请求统计数据和错误信息
- HTML报告：可视化的测试报告
- 错误分析报告：详细的错误分析和建议

## 注意事项

1. **安全性**：
   - 测试用户应是专门用于测试的账户，不要使用生产环境的真实用户
   - 确保测试环境与生产环境隔离

2. **限制**：
   - 注意API的访问频率限制，避免被封禁
   - 大量并发测试可能会对系统造成压力，谨慎使用

3. **数据清理**：
   - 测试完成后，可能需要清理测试过程中创建的订单和持仓

## 常见问题

1. **登录失败**：
   - 检查用户凭证是否正确
   - 确认API主机地址是否可访问

2. **token过期**：
   - 如果API有token过期机制，可能需要定期重新登录
   - 可以修改代码添加token刷新逻辑

3. **请求超时**：
   - 检查网络连接
   - 调整请求超时设置
   - 减少并发用户数
