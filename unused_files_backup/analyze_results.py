"""
分析测试结果脚本
"""

import os
import sys
import glob
import pandas as pd
import matplotlib.pyplot as plt
import logging
from datetime import datetime
from config import RESULTS_DIR

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("analyze_results.log"),
        logging.StreamHandler()
    ]
)
# 已由logger_config导入
# logger = logging.getLogger(__name__)

def analyze_results(test_type=None, result_file=None):
    """
    分析测试结果
    
    参数:
    - test_type: 测试类型，'concurrent'或'fatigue'
    - result_file: 指定的结果文件，如果为None则使用最新的
    """
    try:
        # 确保结果目录存在
        if not os.path.exists(RESULTS_DIR):
            logger.error(f"结果目录不存在: {RESULTS_DIR}")
            return False
        
        # 查找结果文件
        if result_file:
            stats_file = result_file
            if not os.path.exists(stats_file):
                logger.error(f"指定的结果文件不存在: {stats_file}")
                return False
        else:
            # 根据测试类型查找最新的结果文件
            pattern = f"{test_type}_test_stats_*.csv" if test_type else "*_stats_*.csv"
            stats_files = glob.glob(os.path.join(RESULTS_DIR, pattern))
            
            if not stats_files:
                logger.error(f"未找到匹配的结果文件: {pattern}")
                return False
            
            # 按修改时间排序，获取最新的文件
            stats_file = max(stats_files, key=os.path.getmtime)
        
        logger.info(f"分析结果文件: {stats_file}")
        
        # 读取统计数据
        stats_df = pd.read_csv(stats_file)
        
        # 读取错误数据（如果存在）
        error_pattern = os.path.basename(stats_file).replace("stats", "failures")
        error_files = glob.glob(os.path.join(RESULTS_DIR, error_pattern))
        
        if error_files:
            error_file = error_files[0]
            logger.info(f"发现错误数据文件: {error_file}")
            error_df = pd.read_csv(error_file)
            has_errors = True
        else:
            has_errors = False
            logger.info("未发现错误数据文件")
        
        # 生成分析报告
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = os.path.join(RESULTS_DIR, f"analysis_report_{timestamp}.txt")
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("# 性能测试分析报告\n\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"数据文件: {os.path.basename(stats_file)}\n\n")
            
            f.write("## 请求统计\n\n")
            f.write(f"总请求数: {stats_df['Total'].sum()}\n")
            f.write(f"失败请求数: {stats_df['Fails'].sum()}\n")
            f.write(f"平均响应时间: {stats_df['Median Response Time'].mean():.2f} ms\n")
            f.write(f"最大响应时间: {stats_df['Max Response Time'].max():.2f} ms\n")
            f.write(f"请求速率: {stats_df['Requests/s'].mean():.2f} 请求/秒\n\n")
            
            # 如果有错误数据，添加错误分析
            if has_errors:
                f.write("## 错误分析\n\n")
                error_counts = error_df['Error'].value_counts()
                f.write(f"错误类型数: {len(error_counts)}\n")
                f.write("错误类型统计:\n")
                for error_type, count in error_counts.items():
                    f.write(f"- {error_type}: {count} 次\n")
                f.write("\n")
                
                # 详细错误信息
                f.write("### 详细错误信息\n\n")
                for i, row in error_df.iterrows():
                    f.write(f"错误 {i+1}:\n")
                    f.write(f"- 请求: {row['Request']}\n")
                    f.write(f"- 错误: {row['Error']}\n")
                    f.write(f"- 发生时间: {row.get('Timestamp', 'N/A')}\n")
                    f.write("\n")
            
            f.write("## 性能分析\n\n")
            f.write("各端点性能统计:\n\n")
            
            # 按端点分组统计
            for name, group in stats_df.groupby('Name'):
                f.write(f"### 端点: {name}\n")
                f.write(f"- 总请求数: {group['Total'].sum()}\n")
                f.write(f"- 失败率: {group['Fails'].sum() / group['Total'].sum() * 100:.2f}%\n")
                f.write(f"- 平均响应时间: {group['Average Response Time'].mean():.2f} ms\n")
                f.write(f"- 中位数响应时间: {group['Median Response Time'].mean():.2f} ms\n")
                f.write(f"- 90%响应时间: {group['90%'].mean():.2f} ms\n")
                f.write(f"- 95%响应时间: {group['95%'].mean():.2f} ms\n")
                f.write(f"- 99%响应时间: {group['99%'].mean():.2f} ms\n")
                f.write(f"- 最大响应时间: {group['Max Response Time'].max():.2f} ms\n")
                f.write(f"- 请求速率: {group['Requests/s'].mean():.2f} 请求/秒\n")
                f.write("\n")
        
        logger.info(f"分析报告已生成: {report_file}")
        
        # 生成图表
        plot_file = os.path.join(RESULTS_DIR, f"analysis_plot_{timestamp}.png")
        
        # 创建图表
        plt.figure(figsize=(12, 8))
        
        # 响应时间图表
        plt.subplot(2, 1, 1)
        stats_df.groupby('Name')['Average Response Time'].mean().plot(kind='bar', color='skyblue')
        plt.title('各端点平均响应时间')
        plt.ylabel('响应时间 (ms)')
        plt.grid(True, linestyle='--', alpha=0.7)
        
        # 请求速率图表
        plt.subplot(2, 1, 2)
        stats_df.groupby('Name')['Requests/s'].mean().plot(kind='bar', color='lightgreen')
        plt.title('各端点请求速率')
        plt.ylabel('请求/秒')
        plt.grid(True, linestyle='--', alpha=0.7)
        
        plt.tight_layout()
        plt.savefig(plot_file)
        logger.info(f"分析图表已生成: {plot_file}")
        
        return True
        
    except Exception as e:
        logger.error(f"分析结果时发生错误: {str(e)}")
        return False

if __name__ == "__main__":
    # 解析命令行参数
    import argparse
    parser = argparse.ArgumentParser(description='分析性能测试结果')
    parser.add_argument('--type', choices=['concurrent', 'fatigue'], help='测试类型')
    parser.add_argument('--file', help='指定结果文件路径')
    args = parser.parse_args()
    
    analyze_results(args.type, args.file)
