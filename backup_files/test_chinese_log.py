"""
测试中文日志记录
"""

import os
import sys
import logging

def setup_logger(name, log_file):
    """设置日志记录器"""
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)
    
    # 创建格式化器
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    console_handler.setFormatter(formatter)
    
    # 添加处理器到记录器
    logger.addHandler(console_handler)
    
    # 创建文件处理器
    file_handler = logging.FileHandler(log_file, mode='w', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger

def main():
    """主函数"""
    # 创建日志目录
    if not os.path.exists("chinese_logs"):
        os.makedirs("chinese_logs")
    
    # 设置日志记录器
    logger = setup_logger("chinese_test", "chinese_logs/chinese_test.log")
    
    # 记录中文日志
    logger.info("这是一条中文日志信息")
    logger.info("测试特殊字符: !@#$%^&*()_+-={}[]|\\:;\"'<>,.?/~`")
    logger.info("测试Emoji: 😀 🎉 🚀 🔥 👍")
    
    # 读取日志文件
    print("\n日志文件内容:")
    with open("chinese_logs/chinese_test.log", 'r', encoding='utf-8') as f:
        print(f.read())
    
    print("\n测试完成")

if __name__ == "__main__":
    main()
