"""
自动同步配置脚本

此脚本用于在程序启动时自动同步配置文件，确保配置一致性。
"""

import os
import sys
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("auto_sync_config")

def auto_sync_config():
    """
    自动同步配置
    """
    try:
        # 导入同步配置脚本
        sync_script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sync_config_simple.py")
        if not os.path.exists(sync_script_path):
            logger.error(f"同步配置脚本不存在: {sync_script_path}")
            return False
        
        # 执行同步配置脚本
        logger.info("正在同步配置...")
        
        # 使用exec执行脚本
        with open(sync_script_path, 'r', encoding='utf-8') as f:
            script_code = f.read()
        
        # 创建一个新的命名空间
        namespace = {}
        
        # 执行脚本
        exec(script_code, namespace)
        
        # 调用sync_configs函数
        if "sync_configs" in namespace:
            namespace["sync_configs"]()
            logger.info("配置同步完成")
            return True
        else:
            logger.error("同步配置脚本中没有sync_configs函数")
            return False
    except Exception as e:
        logger.error(f"自动同步配置失败: {e}")
        return False

# 将此脚本添加到run_simple.py和run_advanced_test.py中
def add_auto_sync_to_scripts():
    """
    将自动同步配置添加到主脚本中
    """
    scripts = ["run_simple.py", "run_advanced_test.py"]
    
    for script_path in scripts:
        if not os.path.exists(script_path):
            logger.warning(f"脚本不存在: {script_path}")
            continue
        
        try:
            with open(script_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 检查是否已经添加了自动同步代码
            if "auto_sync_config" in content:
                logger.info(f"{script_path} 已经包含自动同步配置代码")
                continue
            
            # 查找导入语句的位置
            import_pos = content.find("import")
            if import_pos == -1:
                logger.warning(f"在 {script_path} 中未找到导入语句")
                continue
            
            # 在导入语句后添加自动同步代码
            auto_sync_code = """
# 自动同步配置
try:
    import auto_sync_config
    auto_sync_config.auto_sync_config()
except ImportError:
    print("警告: 无法导入auto_sync_config模块，配置可能不一致")
"""
            
            # 查找第一个空行的位置
            empty_line_pos = content.find("\n\n", import_pos)
            if empty_line_pos == -1:
                # 如果没有找到空行，就在导入语句后添加
                new_content = content[:import_pos] + auto_sync_code + content[import_pos:]
            else:
                # 在第一个空行后添加
                new_content = content[:empty_line_pos+2] + auto_sync_code + content[empty_line_pos+2:]
            
            # 写回文件
            with open(script_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            logger.info(f"已将自动同步配置代码添加到 {script_path}")
        
        except Exception as e:
            logger.error(f"将自动同步配置添加到 {script_path} 失败: {e}")

if __name__ == "__main__":
    # 自动同步配置
    if auto_sync_config():
        print("配置同步成功")
    else:
        print("配置同步失败")
        sys.exit(1)
    
    # 将自动同步配置添加到主脚本中
    add_auto_sync_to_scripts()
