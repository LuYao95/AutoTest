"""
更新项目中的日志配置
"""

import os
import sys
import re
import logging

# 添加当前目录到Python路径
sys.path.append('.')

# 导入日志配置模块
from src.utils.logger_config import init_logging

# 初始化日志配置
init_logging(level=logging.DEBUG)

# 获取日志记录器
logger = logging.getLogger(__name__)

def create_logs_directory():
    """创建日志目录"""
    if not os.path.exists("logs"):
        os.makedirs("logs")
        logger.info("创建日志目录: logs/")

def update_file(file_path):
    """
    更新文件中的日志配置
    
    参数:
    - file_path: 文件路径
    
    返回:
    - 是否更新了文件
    """
    # 检查文件是否存在
    if not os.path.exists(file_path):
        logger.warning(f"文件不存在: {file_path}")
        return False
    
    # 读取文件内容
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 检查文件是否已经导入了logger_config
    if "from src.utils.logger_config import" in content:
        logger.info(f"文件已经导入了logger_config: {file_path}")
        return False
    
    # 检查是否有日志配置
    has_logging_config = re.search(r'logging\.basicConfig\(', content) is not None
    
    # 如果有日志配置，替换为导入logger_config
    if has_logging_config:
        # 替换日志配置
        new_content = re.sub(
            r'logging\.basicConfig\([^)]*\)',
            '# 使用统一日志配置\nfrom src.utils.logger_config import get_logger\n\n# 获取日志记录器\nlogger = get_logger(__name__)',
            content
        )
        
        # 替换logger = logging.getLogger(__name__)
        new_content = re.sub(
            r'logger\s*=\s*logging\.getLogger\([^)]*\)',
            '# 已由logger_config导入\n# logger = logging.getLogger(__name__)',
            new_content
        )
        
        # 写入文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        logger.info(f"更新了文件中的日志配置: {file_path}")
        return True
    else:
        # 如果没有日志配置，但有导入logging模块
        if "import logging" in content:
            # 在导入logging后添加导入logger_config
            new_content = re.sub(
                r'import logging',
                'import logging\nfrom src.utils.logger_config import get_logger\n\n# 获取日志记录器\nlogger = get_logger(__name__)',
                content
            )
            
            # 写入文件
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            logger.info(f"添加了日志配置: {file_path}")
            return True
    
    logger.info(f"无需更新文件: {file_path}")
    return False

def update_python_files(directory):
    """
    更新目录中的Python文件
    
    参数:
    - directory: 目录路径
    
    返回:
    - 更新的文件数量
    """
    updated_count = 0
    
    # 遍历目录中的所有文件
    for root, dirs, files in os.walk(directory):
        for file in files:
            # 只处理Python文件
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                # 更新文件
                if update_file(file_path):
                    updated_count += 1
    
    return updated_count

def main():
    """主函数"""
    logger.info("开始更新项目中的日志配置...")
    
    # 创建日志目录
    create_logs_directory()
    
    # 更新src目录中的Python文件
    updated_count = update_python_files('src')
    
    # 更新根目录中的Python文件
    root_files = [f for f in os.listdir('.') if f.endswith('.py')]
    for file in root_files:
        if update_file(file):
            updated_count += 1
    
    logger.info(f"更新完成，共更新了 {updated_count} 个文件")
    
    logger.info("请在代码中使用以下方式记录日志:")
    logger.info("  from src.utils.logger_config import get_logger")
    logger.info("  logger = get_logger(__name__)")
    logger.info("  logger.debug('这是一条DEBUG级别的日志消息')")
    logger.info("  logger.info('这是一条INFO级别的日志消息')")
    logger.info("  logger.warning('这是一条WARNING级别的日志消息')")
    logger.info("  logger.error('这是一条ERROR级别的日志消息')")

if __name__ == "__main__":
    main()
