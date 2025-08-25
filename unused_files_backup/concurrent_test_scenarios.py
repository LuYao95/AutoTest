"""
并发测试场景定义
"""

import json
import logging
import os
from datetime import datetime
from typing import Dict, Any, List, Optional

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)s - %(name)s - %(levelname)s - %(message)s')
# 已由logger_config导入
# logger = logging.getLogger(__name__)

# 测试场景定义
class TestScenario:
    """测试场景基类"""
    
    def __init__(self, name: str, description: str, host: str):
        self.name = name
        self.description = description
        self.host = host
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.results_dir = "results"
        
        # 确保结果目录存在
        if not os.path.exists(self.results_dir):
            os.makedirs(self.results_dir)
    
    def get_command(self) -> List[str]:
        """获取Locust命令"""
        raise NotImplementedError("子类必须实现此方法")
    
    def get_result_files(self) -> Dict[str, str]:
        """获取结果文件路径"""
        prefix = f"{self.name}_{self.timestamp}"
        return {
            "stats": os.path.join(self.results_dir, f"{prefix}_stats.csv"),
            "failures": os.path.join(self.results_dir, f"{prefix}_failures.csv"),
            "exceptions": os.path.join(self.results_dir, f"{prefix}_exceptions.csv"),
            "html": os.path.join(self.results_dir, f"{prefix}_report.html")
        }
    
    def save_config(self) -> str:
        """保存测试配置到文件"""
        config_file = os.path.join(self.results_dir, f"{self.name}_{self.timestamp}_config.json")
        config = self.to_dict()
        
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        
        return config_file
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "name": self.name,
            "description": self.description,
            "host": self.host,
            "timestamp": self.timestamp
        }

class RampUpScenario(TestScenario):
    """逐步增加负载的场景"""
    
    def __init__(
        self, 
        name: str, 
        description: str, 
        host: str,
        start_users: int,
        target_users: int,
        spawn_rate: int,
        hold_target_time: str
    ):
        super().__init__(name, description, host)
        self.start_users = start_users
        self.target_users = target_users
        self.spawn_rate = spawn_rate
        self.hold_target_time = hold_target_time
    
    def get_command(self) -> List[str]:
        """获取Locust命令"""
        result_files = self.get_result_files()
        
        return [
            "locust",
            "-f", "locustfile.py",
            "--host", self.host,
            "--headless",
            "--users", str(self.target_users),
            "--spawn-rate", str(self.spawn_rate),
            "--run-time", self.hold_target_time,
            "--csv", os.path.join(self.results_dir, f"{self.name}_{self.timestamp}"),
            "--html", result_files["html"]
        ]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        base_dict = super().to_dict()
        base_dict.update({
            "scenario_type": "ramp_up",
            "start_users": self.start_users,
            "target_users": self.target_users,
            "spawn_rate": self.spawn_rate,
            "hold_target_time": self.hold_target_time
        })
        return base_dict

class SpikeScenario(TestScenario):
    """突发负载场景"""
    
    def __init__(
        self, 
        name: str, 
        description: str, 
        host: str,
        users: int,
        spawn_rate: int,
        run_time: str
    ):
        super().__init__(name, description, host)
        self.users = users
        self.spawn_rate = spawn_rate
        self.run_time = run_time
    
    def get_command(self) -> List[str]:
        """获取Locust命令"""
        result_files = self.get_result_files()
        
        return [
            "locust",
            "-f", "locustfile.py",
            "--host", self.host,
            "--headless",
            "--users", str(self.users),
            "--spawn-rate", str(self.spawn_rate),
            "--run-time", self.run_time,
            "--csv", os.path.join(self.results_dir, f"{self.name}_{self.timestamp}"),
            "--html", result_files["html"]
        ]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        base_dict = super().to_dict()
        base_dict.update({
            "scenario_type": "spike",
            "users": self.users,
            "spawn_rate": self.spawn_rate,
            "run_time": self.run_time
        })
        return base_dict

class ConstantLoadScenario(TestScenario):
    """恒定负载场景"""
    
    def __init__(
        self, 
        name: str, 
        description: str, 
        host: str,
        users: int,
        spawn_rate: int,
        run_time: str
    ):
        super().__init__(name, description, host)
        self.users = users
        self.spawn_rate = spawn_rate
        self.run_time = run_time
    
    def get_command(self) -> List[str]:
        """获取Locust命令"""
        result_files = self.get_result_files()
        
        return [
            "locust",
            "-f", "locustfile.py",
            "--host", self.host,
            "--headless",
            "--users", str(self.users),
            "--spawn-rate", str(self.spawn_rate),
            "--run-time", self.run_time,
            "--csv", os.path.join(self.results_dir, f"{self.name}_{self.timestamp}"),
            "--html", result_files["html"]
        ]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        base_dict = super().to_dict()
        base_dict.update({
            "scenario_type": "constant_load",
            "users": self.users,
            "spawn_rate": self.spawn_rate,
            "run_time": self.run_time
        })
        return base_dict

class StepLoadScenario(TestScenario):
    """阶梯负载场景"""
    
    def __init__(
        self, 
        name: str, 
        description: str, 
        host: str,
        start_users: int,
        end_users: int,
        step_users: int,
        step_time: str,
        spawn_rate: int
    ):
        super().__init__(name, description, host)
        self.start_users = start_users
        self.end_users = end_users
        self.step_users = step_users
        self.step_time = step_time
        self.spawn_rate = spawn_rate
        
        # 计算总运行时间
        steps = (end_users - start_users) // step_users + 1
        # 这里简化处理，假设step_time格式为"30s", "5m"等
        if step_time.endswith('s'):
            seconds = int(step_time[:-1]) * steps
            self.total_run_time = f"{seconds}s"
        elif step_time.endswith('m'):
            minutes = int(step_time[:-1]) * steps
            self.total_run_time = f"{minutes}m"
        elif step_time.endswith('h'):
            hours = int(step_time[:-1]) * steps
            self.total_run_time = f"{hours}h"
        else:
            self.total_run_time = f"{steps * 60}s"  # 默认60秒每步
    
    def get_command(self) -> List[str]:
        """获取Locust命令"""
        result_files = self.get_result_files()
        
        # 注意：这里需要使用自定义的步进负载形状，可能需要扩展Locust
        # 这里简化为使用最终用户数和总时间
        return [
            "locust",
            "-f", "locustfile.py",
            "--host", self.host,
            "--headless",
            "--users", str(self.end_users),
            "--spawn-rate", str(self.spawn_rate),
            "--run-time", self.total_run_time,
            "--csv", os.path.join(self.results_dir, f"{self.name}_{self.timestamp}"),
            "--html", result_files["html"]
        ]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        base_dict = super().to_dict()
        base_dict.update({
            "scenario_type": "step_load",
            "start_users": self.start_users,
            "end_users": self.end_users,
            "step_users": self.step_users,
            "step_time": self.step_time,
            "spawn_rate": self.spawn_rate,
            "total_run_time": self.total_run_time
        })
        return base_dict

# 预定义的测试场景
DEFAULT_SCENARIOS = {
    # 并发测试场景
    "quick_spike": SpikeScenario(
        name="quick_spike",
        description="快速突发负载测试，短时间内大量用户并发访问",
        host="http://localhost:5000",
        users=100,
        spawn_rate=50,
        run_time="30s"
    ),
    
    "moderate_load": ConstantLoadScenario(
        name="moderate_load",
        description="中等负载测试，维持稳定的并发用户数",
        host="http://localhost:5000",
        users=50,
        spawn_rate=10,
        run_time="2m"
    ),
    
    "ramp_up_test": RampUpScenario(
        name="ramp_up_test",
        description="逐步增加负载测试，模拟用户数逐渐增加的场景",
        host="http://localhost:5000",
        start_users=10,
        target_users=100,
        spawn_rate=5,
        hold_target_time="3m"
    ),
    
    "step_load_test": StepLoadScenario(
        name="step_load_test",
        description="阶梯负载测试，按步骤增加用户数",
        host="http://localhost:5000",
        start_users=10,
        end_users=100,
        step_users=10,
        step_time="30s",
        spawn_rate=10
    ),
    
    # 疲劳测试场景
    "long_duration": ConstantLoadScenario(
        name="long_duration",
        description="长时间持续负载测试，检测系统稳定性和资源泄漏",
        host="http://localhost:5000",
        users=20,
        spawn_rate=5,
        run_time="1h"
    )
}
