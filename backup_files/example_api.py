"""
示例API服务器，用于本地测试
"""

from flask import Flask, jsonify, request, abort
import time
import random
import logging

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)
# 已由logger_config导入
# logger = logging.getLogger(__name__)

app = Flask(__name__)

# 模拟数据库
users = [
    {"id": 1, "name": "张三", "email": "zhangsan@example.com"},
    {"id": 2, "name": "李四", "email": "lisi@example.com"},
    {"id": 3, "name": "王五", "email": "wangwu@example.com"}
]

# 计数器，用于模拟服务器负载
request_counter = 0

@app.before_request
def before_request():
    """请求前处理，记录请求信息"""
    global request_counter
    request_counter += 1
    logger.info(f"收到请求: {request.method} {request.path}, 总请求数: {request_counter}")

@app.after_request
def after_request(response):
    """请求后处理，添加响应头"""
    response.headers["X-Request-Count"] = str(request_counter)
    return response

@app.route('/api/users', methods=['GET'])
def get_users():
    """获取所有用户"""
    # 模拟随机延迟
    delay = random.uniform(0.05, 0.5)
    time.sleep(delay)
    
    # 模拟随机错误（5%概率）
    if random.random() < 0.05:
        abort(500, description="随机内部服务器错误")
    
    return jsonify({"users": users, "count": len(users), "delay": delay})

@app.route('/api/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    """获取单个用户"""
    # 模拟随机延迟
    delay = random.uniform(0.01, 0.2)
    time.sleep(delay)
    
    # 模拟随机错误（3%概率）
    if random.random() < 0.03:
        abort(500, description="随机内部服务器错误")
    
    # 查找用户
    user = next((u for u in users if u["id"] == user_id), None)
    if user:
        return jsonify({"user": user, "delay": delay})
    else:
        abort(404, description="用户不存在")

@app.route('/api/users', methods=['POST'])
def create_user():
    """创建用户"""
    # 模拟随机延迟
    delay = random.uniform(0.1, 1.0)
    time.sleep(delay)
    
    # 模拟随机错误（10%概率）
    if random.random() < 0.1:
        abort(500, description="随机内部服务器错误")
    
    # 验证请求数据
    if not request.json or not 'name' in request.json:
        abort(400, description="请求数据无效")
    
    # 创建新用户
    new_user = {
        "id": max(u["id"] for u in users) + 1,
        "name": request.json["name"],
        "email": request.json.get("email", "")
    }
    users.append(new_user)
    
    return jsonify({"user": new_user, "delay": delay}), 201

@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查接口"""
    # 模拟高负载情况下的服务降级
    if request_counter > 1000:
        # 模拟高负载下的延迟
        time.sleep(random.uniform(1.0, 3.0))
        
    return jsonify({
        "status": "ok",
        "requests_served": request_counter,
        "server_time": time.time()
    })

@app.route('/api/slow', methods=['GET'])
def slow_endpoint():
    """模拟慢接口"""
    # 固定的长延迟
    time.sleep(5)
    return jsonify({"status": "completed", "delay": 5})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
