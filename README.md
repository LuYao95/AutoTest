# Python HTTP性能测试工具

基于Locust的HTTP性能测试工具，支持并发测试和疲劳测试，能够详细展示异常数据。

## 功能特点

- **并发测试**：模拟大量用户同时访问，测试系统在高并发下的性能表现
- **疲劳测试**：长时间持续负载，测试系统的稳定性和资源泄漏问题
- **详细的错误报告**：捕获并详细记录所有异常请求，方便排查问题
- **可视化报告**：生成HTML报告和图表，直观展示测试结果
- **灵活配置**：通过配置文件自定义测试参数，无需修改代码

## 安装

1. 克隆代码库：
```
git clone <repository-url>
cd performance
```

2. 安装依赖：
```
pip install -r requirements.txt
```

## 配置

编辑`config.py`文件，修改以下配置：

- `TARGET_HOST`：设置目标主机地址
- `CONCURRENT_TEST`：配置并发测试参数（用户数、生成速率、运行时间）
- `FATIGUE_TEST`：配置疲劳测试参数（用户数、生成速率、运行时间）
- `API_ENDPOINTS`：配置测试的API端点
- `DEFAULT_HEADERS`：配置默认请求头

## 使用方法

### 修改测试脚本

编辑`locustfile.py`文件，根据实际API调用需求修改`PerformanceTestUser`类中的任务：

```python
@task(3)
def get_endpoint(self):
    # 修改为实际的GET请求测试逻辑
    pass

@task(1)
def post_endpoint(self):
    # 修改为实际的POST请求测试逻辑
    pass
```

### 运行并发测试

```
python run_concurrent_test.py
```

### 运行疲劳测试

```
python run_fatigue_test.py
```

### 分析测试结果

```
python analyze_results.py --type concurrent  # 分析最新的并发测试结果
python analyze_results.py --type fatigue     # 分析最新的疲劳测试结果
python analyze_results.py --file results/specific_file.csv  # 分析指定的结果文件
```

### Web界面运行

也可以通过Locust的Web界面运行测试：

```
locust -f locustfile.py --host=https://example.com
```

然后在浏览器中访问`http://localhost:8089`配置并启动测试。

## 结果输出

测试结果将保存在`results`目录下：

- CSV文件：包含请求统计数据
- HTML报告：可视化的测试报告
- 错误日志：记录异常请求的详细信息

## 常见问题

1. **连接超时**：检查目标主机是否可达，或增加超时设置
2. **内存占用过高**：减少并发用户数或使用分布式模式
3. **请求失败率高**：检查网络连接和目标服务器负载

## 许可证

MIT
