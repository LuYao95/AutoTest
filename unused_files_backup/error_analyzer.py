"""
错误分析和异常数据展示工具
"""

import os
import sys
import json
import logging
import argparse
import glob
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
from typing import Dict, List, Any, Optional
import re

# 配置日志
# 使用统一日志配置
from src.utils.logger_config import get_logger

# 获取日志记录器
logger = get_logger(__name__)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("error_analyzer.log"),
        logging.StreamHandler()
    ]
)
# 已由logger_config导入
# logger = logging.getLogger(__name__)

class ErrorAnalyzer:
    """错误分析器类"""
    
    def __init__(self, results_dir: str = "results"):
        self.results_dir = results_dir
        
        # 确保结果目录存在
        if not os.path.exists(self.results_dir):
            os.makedirs(self.results_dir)
    
    def find_error_files(self, pattern: str = "*failures*.csv") -> List[str]:
        """查找错误文件"""
        search_pattern = os.path.join(self.results_dir, pattern)
        files = glob.glob(search_pattern)
        return sorted(files, key=os.path.getmtime, reverse=True)
    
    def find_stats_files(self, pattern: str = "*stats*.csv") -> List[str]:
        """查找统计文件"""
        search_pattern = os.path.join(self.results_dir, pattern)
        files = glob.glob(search_pattern)
        return sorted(files, key=os.path.getmtime, reverse=True)
    
    def find_exceptions_files(self, pattern: str = "*exceptions*.csv") -> List[str]:
        """查找异常文件"""
        search_pattern = os.path.join(self.results_dir, pattern)
        files = glob.glob(search_pattern)
        return sorted(files, key=os.path.getmtime, reverse=True)
    
    def find_custom_error_files(self, pattern: str = "*error_responses*.csv") -> List[str]:
        """查找自定义错误文件"""
        search_pattern = os.path.join(self.results_dir, pattern)
        files = glob.glob(search_pattern)
        return sorted(files, key=os.path.getmtime, reverse=True)
    
    def analyze_errors(self, error_file: str = None) -> Optional[pd.DataFrame]:
        """分析错误数据"""
        # 如果未指定文件，使用最新的
        if not error_file:
            error_files = self.find_error_files()
            if not error_files:
                logger.error("未找到错误文件")
                return None
            error_file = error_files[0]
        
        logger.info(f"分析错误文件: {error_file}")
        
        try:
            # 读取CSV文件
            df = pd.read_csv(error_file)
            
            if df.empty:
                logger.info("错误文件为空，没有错误数据")
                return None
            
            # 基本统计
            error_count = len(df)
            unique_errors = df['Error'].nunique()
            unique_requests = df['Request'].nunique()
            
            logger.info(f"错误总数: {error_count}")
            logger.info(f"唯一错误类型数: {unique_errors}")
            logger.info(f"受影响的请求类型数: {unique_requests}")
            
            # 错误类型统计
            error_types = df['Error'].value_counts()
            logger.info("\n错误类型统计:")
            for error_type, count in error_types.items():
                logger.info(f"- {error_type}: {count} 次 ({count/error_count*100:.1f}%)")
            
            # 请求类型统计
            request_types = df['Request'].value_counts()
            logger.info("\n请求类型统计:")
            for request_type, count in request_types.items():
                logger.info(f"- {request_type}: {count} 次 ({count/error_count*100:.1f}%)")
            
            return df
            
        except Exception as e:
            logger.error(f"分析错误文件时发生异常: {str(e)}")
            return None
    
    def analyze_custom_errors(self, error_file: str = None) -> Optional[pd.DataFrame]:
        """分析自定义错误数据"""
        # 如果未指定文件，使用最新的
        if not error_file:
            error_files = self.find_custom_error_files()
            if not error_files:
                logger.error("未找到自定义错误文件")
                return None
            error_file = error_files[0]
        
        logger.info(f"分析自定义错误文件: {error_file}")
        
        try:
            # 读取CSV文件
            df = pd.read_csv(error_file)
            
            if df.empty:
                logger.info("自定义错误文件为空，没有错误数据")
                return None
            
            # 基本统计
            error_count = len(df)
            
            logger.info(f"自定义错误总数: {error_count}")
            
            # 错误类型统计
            if 'exception' in df.columns:
                error_types = df['exception'].value_counts()
                logger.info("\n异常类型统计:")
                for error_type, count in error_types.items():
                    logger.info(f"- {error_type}: {count} 次 ({count/error_count*100:.1f}%)")
            
            # 请求类型统计
            if 'request_type' in df.columns and 'name' in df.columns:
                df['request'] = df['request_type'] + " " + df['name']
                request_types = df['request'].value_counts()
                logger.info("\n请求类型统计:")
                for request_type, count in request_types.items():
                    logger.info(f"- {request_type}: {count} 次 ({count/error_count*100:.1f}%)")
            
            # 状态码统计
            if 'status_code' in df.columns:
                status_codes = df['status_code'].value_counts()
                logger.info("\n状态码统计:")
                for status_code, count in status_codes.items():
                    logger.info(f"- {status_code}: {count} 次 ({count/error_count*100:.1f}%)")
            
            return df
            
        except Exception as e:
            logger.error(f"分析自定义错误文件时发生异常: {str(e)}")
            return None
    
    def generate_error_report(self, error_df: Optional[pd.DataFrame] = None, custom_error_df: Optional[pd.DataFrame] = None) -> str:
        """生成错误报告"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = os.path.join(self.results_dir, f"error_analysis_report_{timestamp}.txt")
        
        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write("# HTTP性能测试错误分析报告\n\n")
                f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                
                # Locust标准错误报告
                if error_df is not None and not error_df.empty:
                    f.write("## Locust标准错误分析\n\n")
                    
                    # 错误总数
                    error_count = len(error_df)
                    f.write(f"错误总数: {error_count}\n")
                    
                    # 唯一错误类型
                    unique_errors = error_df['Error'].nunique()
                    f.write(f"唯一错误类型数: {unique_errors}\n")
                    
                    # 受影响的请求类型
                    unique_requests = error_df['Request'].nunique()
                    f.write(f"受影响的请求类型数: {unique_requests}\n\n")
                    
                    # 错误类型统计
                    f.write("### 错误类型统计\n\n")
                    error_types = error_df['Error'].value_counts()
                    for error_type, count in error_types.items():
                        f.write(f"- **{error_type}**: {count} 次 ({count/error_count*100:.1f}%)\n")
                    f.write("\n")
                    
                    # 请求类型统计
                    f.write("### 请求类型统计\n\n")
                    request_types = error_df['Request'].value_counts()
                    for request_type, count in request_types.items():
                        f.write(f"- **{request_type}**: {count} 次 ({count/error_count*100:.1f}%)\n")
                    f.write("\n")
                    
                    # 详细错误样本
                    f.write("### 错误样本\n\n")
                    for error_type in error_types.index[:5]:  # 最多显示前5种错误类型
                        samples = error_df[error_df['Error'] == error_type].head(3)  # 每种类型最多显示3个样本
                        f.write(f"#### {error_type}\n\n")
                        for _, row in samples.iterrows():
                            f.write(f"- 请求: {row['Request']}\n")
                            f.write(f"  错误: {row['Error']}\n")
                            if 'Occurrences' in row:
                                f.write(f"  出现次数: {row['Occurrences']}\n")
                            f.write("\n")
                
                # 自定义错误报告
                if custom_error_df is not None and not custom_error_df.empty:
                    f.write("## 自定义错误分析\n\n")
                    
                    # 错误总数
                    error_count = len(custom_error_df)
                    f.write(f"自定义错误总数: {error_count}\n\n")
                    
                    # 异常类型统计
                    if 'exception' in custom_error_df.columns:
                        f.write("### 异常类型统计\n\n")
                        error_types = custom_error_df['exception'].value_counts()
                        for error_type, count in error_types.items():
                            f.write(f"- **{error_type}**: {count} 次 ({count/error_count*100:.1f}%)\n")
                        f.write("\n")
                    
                    # 请求类型统计
                    if 'request_type' in custom_error_df.columns and 'name' in custom_error_df.columns:
                        custom_error_df['request'] = custom_error_df['request_type'] + " " + custom_error_df['name']
                        f.write("### 请求类型统计\n\n")
                        request_types = custom_error_df['request'].value_counts()
                        for request_type, count in request_types.items():
                            f.write(f"- **{request_type}**: {count} 次 ({count/error_count*100:.1f}%)\n")
                        f.write("\n")
                    
                    # 状态码统计
                    if 'status_code' in custom_error_df.columns:
                        f.write("### 状态码统计\n\n")
                        status_codes = custom_error_df['status_code'].value_counts()
                        for status_code, count in status_codes.items():
                            f.write(f"- **{status_code}**: {count} 次 ({count/error_count*100:.1f}%)\n")
                        f.write("\n")
                    
                    # 详细错误样本
                    f.write("### 详细错误样本\n\n")
                    samples = custom_error_df.head(10)  # 最多显示10个样本
                    for i, row in samples.iterrows():
                        f.write(f"#### 样本 {i+1}\n\n")
                        
                        if 'request_type' in row and 'name' in row:
                            f.write(f"- 请求类型: {row['request_type']} {row['name']}\n")
                        
                        if 'response_time' in row:
                            f.write(f"- 响应时间: {row['response_time']} ms\n")
                        
                        if 'exception' in row:
                            f.write(f"- 异常: {row['exception']}\n")
                        
                        if 'status_code' in row:
                            f.write(f"- 状态码: {row['status_code']}\n")
                        
                        if 'response_text' in row and pd.notna(row['response_text']):
                            # 限制响应文本长度
                            response_text = str(row['response_text'])
                            if len(response_text) > 500:
                                response_text = response_text[:500] + "..."
                            f.write(f"- 响应内容: {response_text}\n")
                        
                        if 'timestamp' in row:
                            f.write(f"- 时间戳: {row['timestamp']}\n")
                        
                        f.write("\n")
                
                # 如果没有错误数据
                if (error_df is None or error_df.empty) and (custom_error_df is None or custom_error_df.empty):
                    f.write("## 无错误数据\n\n")
                    f.write("在分析的测试结果中没有发现错误数据。\n")
                
                f.write("\n## 结论与建议\n\n")
                
                # 根据错误数据生成一些建议
                if error_df is not None and not error_df.empty:
                    error_types = error_df['Error'].value_counts()
                    
                    # 检查是否有连接超时
                    if any("timeout" in str(error).lower() for error in error_types.index):
                        f.write("- **连接超时问题**: 检测到连接超时错误，建议检查网络连接和服务器负载，可能需要增加超时设置。\n")
                    
                    # 检查是否有HTTP错误
                    http_errors = [error for error in error_types.index if re.search(r'HTTP (\d+)', str(error))]
                    if http_errors:
                        f.write("- **HTTP错误**: 检测到HTTP状态码错误，建议检查服务器日志和相关端点的实现。\n")
                    
                    # 检查是否有连接拒绝
                    if any("connection refused" in str(error).lower() for error in error_types.index):
                        f.write("- **连接被拒绝**: 服务器可能未运行或防火墙阻止了连接，请检查服务状态和网络配置。\n")
                
                # 通用建议
                f.write("- **性能优化**: 对于响应时间较长的请求，考虑优化服务端处理逻辑或增加缓存。\n")
                f.write("- **错误处理**: 确保客户端代码能够正确处理所有可能的错误情况，包括超时和服务不可用。\n")
                f.write("- **监控**: 建立持续监控系统，及时发现和解决生产环境中的问题。\n")
            
            logger.info(f"错误分析报告已生成: {report_file}")
            return report_file
            
        except Exception as e:
            logger.error(f"生成错误报告时发生异常: {str(e)}")
            return ""
    
    def generate_error_charts(self, error_df: Optional[pd.DataFrame] = None, custom_error_df: Optional[pd.DataFrame] = None) -> str:
        """生成错误图表"""
        if (error_df is None or error_df.empty) and (custom_error_df is None or custom_error_df.empty):
            logger.warning("没有错误数据，无法生成图表")
            return ""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        chart_file = os.path.join(self.results_dir, f"error_analysis_chart_{timestamp}.png")
        
        try:
            # 创建图表
            fig = plt.figure(figsize=(12, 10))
            
            # 计算需要的子图数量
            num_plots = 0
            if error_df is not None and not error_df.empty:
                num_plots += 2  # 错误类型和请求类型
            if custom_error_df is not None and not custom_error_df.empty:
                if 'exception' in custom_error_df.columns:
                    num_plots += 1  # 异常类型
                if 'status_code' in custom_error_df.columns:
                    num_plots += 1  # 状态码
            
            plot_index = 1
            
            # Locust标准错误图表
            if error_df is not None and not error_df.empty:
                # 错误类型图表
                plt.subplot(num_plots, 1, plot_index)
                error_types = error_df['Error'].value_counts().head(10)  # 最多显示前10种错误
                error_types.plot(kind='barh', color='salmon')
                plt.title('错误类型分布')
                plt.xlabel('出现次数')
                plt.ylabel('错误类型')
                plt.grid(True, linestyle='--', alpha=0.7)
                plot_index += 1
                
                # 请求类型图表
                plt.subplot(num_plots, 1, plot_index)
                request_types = error_df['Request'].value_counts().head(10)  # 最多显示前10种请求
                request_types.plot(kind='barh', color='skyblue')
                plt.title('受影响的请求类型分布')
                plt.xlabel('出现次数')
                plt.ylabel('请求类型')
                plt.grid(True, linestyle='--', alpha=0.7)
                plot_index += 1
            
            # 自定义错误图表
            if custom_error_df is not None and not custom_error_df.empty:
                # 异常类型图表
                if 'exception' in custom_error_df.columns:
                    plt.subplot(num_plots, 1, plot_index)
                    error_types = custom_error_df['exception'].value_counts().head(10)
                    error_types.plot(kind='barh', color='lightgreen')
                    plt.title('自定义异常类型分布')
                    plt.xlabel('出现次数')
                    plt.ylabel('异常类型')
                    plt.grid(True, linestyle='--', alpha=0.7)
                    plot_index += 1
                
                # 状态码图表
                if 'status_code' in custom_error_df.columns:
                    plt.subplot(num_plots, 1, plot_index)
                    status_codes = custom_error_df['status_code'].value_counts()
                    status_codes.plot(kind='barh', color='orange')
                    plt.title('HTTP状态码分布')
                    plt.xlabel('出现次数')
                    plt.ylabel('状态码')
                    plt.grid(True, linestyle='--', alpha=0.7)
                    plot_index += 1
            
            plt.tight_layout()
            plt.savefig(chart_file)
            plt.close()
            
            logger.info(f"错误分析图表已生成: {chart_file}")
            return chart_file
            
        except Exception as e:
            logger.error(f"生成错误图表时发生异常: {str(e)}")
            return ""
    
    def run_analysis(self, error_file: str = None, custom_error_file: str = None) -> bool:
        """运行完整的错误分析"""
        try:
            # 分析标准错误
            error_df = self.analyze_errors(error_file)
            
            # 分析自定义错误
            custom_error_df = self.analyze_custom_errors(custom_error_file)
            
            # 生成报告
            report_file = self.generate_error_report(error_df, custom_error_df)
            
            # 生成图表
            chart_file = self.generate_error_charts(error_df, custom_error_df)
            
            return True
            
        except Exception as e:
            logger.error(f"运行错误分析时发生异常: {str(e)}")
            return False

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='分析性能测试错误数据')
    parser.add_argument('--error-file', help='Locust错误文件路径')
    parser.add_argument('--custom-error-file', help='自定义错误文件路径')
    parser.add_argument('--results-dir', default='results', help='结果目录')
    
    args = parser.parse_args()
    
    analyzer = ErrorAnalyzer(results_dir=args.results_dir)
    analyzer.run_analysis(args.error_file, args.custom_error_file)

if __name__ == "__main__":
    main()
