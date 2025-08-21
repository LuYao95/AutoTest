"""
性能测试配置文件
"""

# 测试目标配置
TARGET_HOST = "https://example.com"  # 替换为实际的目标主机

# 并发测试配置
CONCURRENT_TEST = {
    "users": 100,           # 并发用户数
    "spawn_rate": 10,       # 每秒启动的用户数
    "run_time": "5m",       # 运行时间，格式: 30s, 5m, 1h
    "host": TARGET_HOST,
}

# 疲劳测试配置
FATIGUE_TEST = {
    "users": 20,            # 并发用户数
    "spawn_rate": 2,        # 每秒启动的用户数
    "run_time": "2h",       # 运行时间，格式: 30s, 5m, 1h, 2h
    "host": TARGET_HOST,
}

# API端点配置
API_ENDPOINTS = {
    "get_endpoint": "/api/endpoint",
    "post_endpoint": "/api/endpoint",
    # 可以添加更多端点
}

# 请求头配置
DEFAULT_HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "Locust Performance Test",
    # 可以添加更多请求头
}

# 日志配置
LOG_CONFIG = {
    "level": "INFO",  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "filename": "performance_test.log",
}

# 结果输出配置
RESULTS_DIR = "results"
