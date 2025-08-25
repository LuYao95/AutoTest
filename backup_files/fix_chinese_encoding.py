"""
修复中文编码问题
"""

import os
import sys
import codecs

# 添加当前目录到Python路径
sys.path.append('.')

def fix_direct_logger():
    """修复direct_logger.py中的编码设置"""
    file_path = "src/utils/direct_logger.py"
    
    # 读取文件内容
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 修改文件处理器的编码设置
    if "encoding='utf-8'" not in content:
        # 修改RotatingFileHandler
        content = content.replace(
            "file_handler = RotatingFileHandler(",
            "file_handler = RotatingFileHandler("
        )
        content = content.replace(
            "maxBytes=max_bytes, backupCount=backup_count)",
            "maxBytes=max_bytes, backupCount=backup_count, encoding='utf-8')"
        )
        
        # 修改TimedRotatingFileHandler
        content = content.replace(
            "file_handler = TimedRotatingFileHandler(",
            "file_handler = TimedRotatingFileHandler("
        )
        content = content.replace(
            "when=\"midnight\", interval=1, backupCount=backup_count)",
            "when=\"midnight\", interval=1, backupCount=backup_count, encoding='utf-8')"
        )
        
        # 修改FileHandler
        content = content.replace(
            "file_handler = logging.FileHandler(log_file, mode='a')",
            "file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')"
        )
        
        # 修改StreamHandler
        content = content.replace(
            "console_handler = logging.StreamHandler()",
            "console_handler = logging.StreamHandler(sys.stdout)"
        )
    
    # 写入修改后的内容
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"已修复 {file_path} 中的编码设置")

def add_utf8_bom():
    """为日志文件添加UTF-8 BOM标记"""
    log_dir = "runtime_logs"
    
    # 遍历日志目录
    for root, dirs, files in os.walk(log_dir):
        for file in files:
            if file.endswith(".log"):
                file_path = os.path.join(root, file)
                
                # 读取文件内容
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 写入带BOM的UTF-8文件
                with codecs.open(file_path, 'w', encoding='utf-8-sig') as f:
                    f.write(content)
                
                print(f"已为 {file_path} 添加UTF-8 BOM标记")

def main():
    """主函数"""
    print("开始修复中文编码问题...")
    
    # 修复direct_logger.py中的编码设置
    fix_direct_logger()
    
    # 为日志文件添加UTF-8 BOM标记
    add_utf8_bom()
    
    print("中文编码问题修复完成")

if __name__ == "__main__":
    main()
