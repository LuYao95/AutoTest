"""
期货交易基础功能
"""

import os
import json
import time
import queue
import random
import logging
import threading
import bisect
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

# 配置日志
logger = logging.getLogger(__name__)

def weighted_random_choice(choices):
    """
    根据权重随机选择
    
    参数:
    - choices: 字典，键为选项，值为权重
    
    返回:
    - 随机选择的选项
    """
    # 验证输入
    if not choices or not isinstance(choices, dict):
        logger.error("选项必须是非空字典")
        return None
    
    # 提取选项和权重
    options = list(choices.keys())
    weights = list(choices.values())
    
    # 验证权重
    if any(w < 0 for w in weights):
        logger.error("权重必须非负")
        return None
    
    # 计算总权重
    total_weight = sum(weights)
    if total_weight <= 0:
        logger.error("总权重必须大于0")
        return None
    
    # 随机选择
    r = random.uniform(0, total_weight)
    cumulative_weight = 0
    for option, weight in zip(options, weights):
        cumulative_weight += weight
        if r <= cumulative_weight:
            return option
    
    # 如果由于浮点误差导致没有返回，则返回最后一个选项
    return options[-1]

def get_random_symbols_count():
    """
    获取随机下单标的数量
    
    返回:
    - 随机标的数量
    """
    # 根据测试模式获取配置
    from src.config.test_config import TEST_MODE_PERFORMANCE, TEST_MODE_FATIGUE, TEST_CONFIG
    
    global test_mode
    config = TEST_CONFIG.get(test_mode, TEST_CONFIG[TEST_MODE_PERFORMANCE])
    
    # 获取标的数量范围
    min_count = config.get("symbols_count_min", 1)
    max_count = config.get("symbols_count_max", 3)
    
    # 随机选择标的数量，使用加权随机，倾向于选择较少的标的
    weights = {}
    for i in range(min_count, max_count + 1):
        weights[i] = max_count + 1 - i  # 权重与数量成反比
    
    return weighted_random_choice(weights)

def get_random_holding_time():
    """
    获取随机持仓时间
    
    返回:
    - 随机持仓时间（秒）
    """
    # 根据测试模式获取配置
    from src.config.test_config import TEST_MODE_PERFORMANCE, TEST_MODE_FATIGUE, TEST_CONFIG
    
    global test_mode
    config = TEST_CONFIG.get(test_mode, TEST_CONFIG[TEST_MODE_FATIGUE])
    
    # 获取持仓时间范围
    min_time = config.get("wait_time_min", 10)
    max_time = config.get("wait_time_max", 60)
    
    # 随机选择持仓时间，使用加权随机，倾向于选择较短的时间
    if min_time == max_time:
        return min_time
    
    # 创建时间区间和权重
    intervals = []
    weights = []
    
    # 对于疲劳测试，我们使用对数分布的时间区间
    if max_time > 60:  # 如果最大时间大于1分钟，则使用对数分布
        # 创建对数分布的时间点
        import math
        num_points = 10  # 将时间范围分成10个点
        for i in range(num_points + 1):
            # 使用对数分布计算时间点
            if i == 0:
                time_point = min_time
            elif i == num_points:
                time_point = max_time
            else:
                # 对数分布公式: min_time * (max_time/min_time)^(i/num_points)
                time_point = min_time * math.pow(max_time/min_time, i/num_points)
            intervals.append(int(time_point))
        
        # 为每个区间分配权重，权重与区间长度成反比
        for i in range(len(intervals) - 1):
            interval_length = intervals[i+1] - intervals[i]
            weight = 1.0 / interval_length if interval_length > 0 else 1.0
            weights.append(weight)
    else:
        # 对于较短的时间范围，使用均匀分布
        intervals = list(range(min_time, max_time + 1))
        weights = [1] * len(intervals)
    
    # 归一化权重
    total_weight = sum(weights)
    weights = [w / total_weight for w in weights]
    
    # 使用二分搜索选择时间
    r = random.random()
    cumulative_weights = [0]
    for w in weights:
        cumulative_weights.append(cumulative_weights[-1] + w)
    
    # 二分搜索找到第一个大于r的累积权重的索引
    i = bisect.bisect(cumulative_weights, r) - 1
    
    # 如果是最后一个区间，直接返回最大时间
    if i >= len(intervals) - 1:
        return max_time
    
    # 在选定的区间内随机选择一个时间
    if len(intervals) > 1:
        return random.randint(intervals[i], intervals[i+1])
    else:
        return intervals[0]

# 任务调度相关
scheduled_tasks = []  # 用于存储计划任务 [(执行时间, 用户ID, 任务类型), ...]
scheduler_lock = threading.RLock()

def schedule_task(user_id, task_type, delay_seconds):
    """
    调度延迟任务
    
    参数:
    - user_id: 用户ID
    - task_type: 任务类型
    - delay_seconds: 延迟时间（秒）
    """
    with scheduler_lock:
        execution_time = time.time() + delay_seconds
        scheduled_tasks.append((execution_time, user_id, task_type))
        scheduled_tasks.sort()  # 按执行时间排序
        logger.info(f"调度任务: 用户={user_id}, 类型={task_type}, 延迟={delay_seconds}秒, 执行时间={datetime.fromtimestamp(execution_time)}")

def get_due_tasks():
    """
    获取到期的任务
    
    返回:
    - 到期任务列表 [(用户ID, 任务类型), ...]
    """
    with scheduler_lock:
        now = time.time()
        due_index = 0
        
        # 找到所有到期的任务
        for i, (execution_time, _, _) in enumerate(scheduled_tasks):
            if execution_time <= now:
                due_index = i + 1
            else:
                break
        
        # 提取到期任务
        due_tasks = [(user_id, task_type) for (_, user_id, task_type) in scheduled_tasks[:due_index]]
        
        # 移除已处理的任务
        scheduled_tasks[:due_index] = []
        
        return due_tasks

def start_scheduler():
    """启动任务调度器"""
    def scheduler_worker():
        while True:
            try:
                # 获取到期任务
                due_tasks = get_due_tasks()
                
                # 处理到期任务
                for user_id, task_type in due_tasks:
                    if task_type == "close_all":
                        logger.info(f"执行调度任务: 用户={user_id}, 类型=一键全平")
                        # 获取用户信息
                        from src.utils.token_storage import token_storage
                        
                        # 尝试从两种模式获取token
                        token_info = token_storage.get_token(user_id, mode="OC")
                        if not token_info:
                            token_info = token_storage.get_token(user_id, mode="BS")
                        
                        if token_info:
                            user_info = {
                                'Authorization': token_info.get('Authorization', ''),
                                'device_id': token_info.get('device_id', ''),
                                'device-uuid': token_info.get('device_uuid', ''),
                                'refresh-token': token_info.get('refresh_token', '')
                            }
                            
                            # 执行一键全平
                            from src.api.position import FuturesPosition
                            futures_position = FuturesPosition()
                            futures_position.close_all_positions(user_info)
                        else:
                            logger.error(f"找不到用户 {user_id} 的Token信息")
                    else:
                        logger.warning(f"未知的任务类型: {task_type}")
                
                # 休眠一段时间
                time.sleep(0.1)
            except Exception as e:
                logger.error(f"任务调度器异常: {e}")
                time.sleep(1)  # 发生异常时，休眠1秒后重试
    
    scheduler_thread = threading.Thread(target=scheduler_worker, daemon=True)
    scheduler_thread.start()
    logger.info("任务调度器已启动")
