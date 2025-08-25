"""
查找所有包含错误日志配置的Python文件
"""

import re
import os

def find_logger_errors():
    """查找所有包含错误日志配置的Python文件"""
    errors = []
    
    for root, dirs, files in os.walk('.'):
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if re.search(r'logger\s*=\s*get_logger\([^)]*\)s\s*-', content):
                            errors.append(file_path)
                except Exception as e:
                    print(f"读取文件 {file_path} 失败: {e}")
    
    print('需要修复的文件:')
    for file_path in errors:
        print(f"  {file_path}")
    
    return errors

def fix_logger_errors(files):
    """修复所有包含错误日志配置的Python文件"""
    fixed_count = 0
    
    for file_path in files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 替换错误的日志配置
            new_content = re.sub(
                r'logger\s*=\s*get_logger\([^)]*\)s\s*-\s*%\(levelname\)s\s*-\s*%\(message\)s\',\s*handlers=\[[^\]]*\]\s*\)\s*#\s*已由logger_config导入\s*#\s*logger\s*=\s*logging\.getLogger\([^)]*\)',
                'logger = get_logger(__name__)',
                content
            )
            
            # 写入文件
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            fixed_count += 1
            print(f"已修复文件: {file_path}")
        except Exception as e:
            print(f"修复文件 {file_path} 失败: {e}")
    
    print(f"共修复了 {fixed_count} 个文件")

if __name__ == "__main__":
    print("开始查找错误的日志配置...")
    error_files = find_logger_errors()
    
    if error_files:
        print(f"\n找到 {len(error_files)} 个文件包含错误的日志配置")
        fix = input("是否修复这些文件? (y/n): ")
        if fix.lower() == 'y':
            fix_logger_errors(error_files)
    else:
        print("没有找到错误的日志配置")
