#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
容量评估工具主程序
整合所有模块，完成从数据解压到Word文档生成的全流程
"""

import argparse
import os
import sys
from datetime import datetime

import config
from extract_data import extract_and_classify_data, cleanup_temp_dir
from performance_data import organize_performance_data
from license_data import organize_license_data
from calculate_capacity import calculate_all_capacity
from update_docx import update_word_document


def parse_args():
    """
    解析命令行参数
    
    Returns:
        argparse.Namespace: 参数对象
    """
    parser = argparse.ArgumentParser(
        description='容量评估工具 - 自动计算并生成容量评估报告',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py --input 容量评估数据 --template 容量评估_20260602.docx
  python main.py --input 容量评估数据 --date 20260604 --output 输出报告.docx
        """
    )
    
    parser.add_argument(
        '--input',
        type=str,
        default='容量评估数据',
        help='输入数据目录路径（默认：容量评估数据）'
    )
    
    parser.add_argument(
        '--template',
        type=str,
        default='容量评估_20260602.docx',
        help='Word模板文件路径（默认：容量评估_20260602.docx）'
    )
    
    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='输出文件路径（可选，默认自动生成：容量评估_{date}.docx）'
    )
    
    parser.add_argument(
        '--date',
        type=str,
        default=None,
        help='评估日期（格式：YYYYMMDD，可选，默认从数据文件名提取）'
    )
    
    parser.add_argument(
        '--no-cleanup',
        action='store_true',
        help='不清理临时文件（用于调试）'
    )
    
    return parser.parse_args()


def extract_date_from_filename(files_list):
    """
    从文件名中提取评估日期
    
    Args:
        files_list: 文件路径列表
    
    Returns:
        str: 日期字符串（如 "20260604"）
    """
    for file_path in files_list:
        filename = os.path.basename(file_path)
        
        # 文件名格式: 性能管理-历史查询-AMF容量评估-ztelx-20260604171347.xlsx
        # 提取日期部分: 20260604
        import re
        match = re.search(r'(\d{8})\d{6}\.', filename)
        if match:
            date_str = match.group(1)
            print(f"从文件名提取日期: {date_str}")
            return date_str
    
    # 如果无法提取，使用当前日期
    current_date = datetime.now().strftime('%Y%m%d')
    print(f"使用当前日期: {current_date}")
    return current_date


def validate_input(input_dir, template_path):
    """
    验证输入文件和目录
    
    Args:
        input_dir: 输入数据目录
        template_path: Word模板文件路径
    
    Returns:
        bool: 是否验证通过
    """
    print("\n验证输入...")
    
    # 检查输入目录是否存在
    if not os.path.exists(input_dir):
        print(f"错误: 输入目录不存在: {input_dir}")
        return False
    
    # 检查是否有zip文件
    import glob
    zip_files = glob.glob(os.path.join(input_dir, '*.zip'))
    if len(zip_files) == 0:
        print(f"警告: 输入目录中没有zip文件")
        # 检查是否有已解压的文件（可能直接放在目录中）
        xlsx_files = glob.glob(os.path.join(input_dir, '*.xlsx'))
        html_files = glob.glob(os.path.join(input_dir, '*.html'))
        if len(xlsx_files) == 0 and len(html_files) == 0:
            print(f"错误: 输入目录中没有数据文件")
            return False
    
    # 检查Word模板是否存在
    if not os.path.exists(template_path):
        print(f"错误: Word模板文件不存在: {template_path}")
        return False
    
    print("✓ 输入验证通过")
    return True


def main():
    """
    主函数
    """
    print("=" * 80)
    print("容量评估工具")
    print("=" * 80)
    
    # 解析命令行参数
    args = parse_args()
    
    print("\n配置参数:")
    print(f"  输入目录: {args.input}")
    print(f"  Word模板: {args.template}")
    print(f"  输出文件: {args.output if args.output else '自动生成'}")
    print(f"  评估日期: {args.date if args.date else '自动提取'}")
    print(f"  清理临时: {'否' if args.no_cleanup else '是'}")
    
    # 验证输入
    if not validate_input(args.input, args.template):
        sys.exit(1)
    
    # 步骤1: 解压和分类数据
    print("\n" + "=" * 80)
    print("步骤1: 解压和分类数据")
    print("=" * 80)
    
    try:
        data_info = extract_and_classify_data(args.input)
        
        performance_files = data_info['performance_files']
        license_files = data_info['license_files']
        temp_dir = data_info['temp_dir']
        
        if len(performance_files) == 0:
            print("警告: 没有找到性能数据文件")
        
        if len(license_files) == 0:
            print("警告: 没有找到License数据文件")
        
    except Exception as e:
        print(f"错误: 解压数据失败: {e}")
        sys.exit(1)
    
    # 步骤2: 读取性能数据
    print("\n" + "=" * 80)
    print("步骤2: 读取性能数据")
    print("=" * 80)
    
    try:
        performance_data = organize_performance_data(performance_files)
        
        # 统计数据
        print("\n性能数据统计:")
        for ne_type, df in performance_data.items():
            print(f"  {ne_type}: {len(df)} 行数据")
        
    except Exception as e:
        print(f"错误: 读取性能数据失败: {e}")
        if not args.no_cleanup:
            cleanup_temp_dir(temp_dir)
        sys.exit(1)
    
    # 步骤3: 解析License数据
    print("\n" + "=" * 80)
    print("步骤3: 解析License数据")
    print("=" * 80)
    
    try:
        license_data = organize_license_data(license_files)
        
        # 统计数据
        print("\nLicense数据统计:")
        print(f"  网元数量: {len(license_data)}")
        
    except Exception as e:
        print(f"错误: 解析License数据失败: {e}")
        if not args.no_cleanup:
            cleanup_temp_dir(temp_dir)
        sys.exit(1)
    
    # 步骤4: 计算容量利用率
    print("\n" + "=" * 80)
    print("步骤4: 计算容量利用率")
    print("=" * 80)
    
    try:
        capacity_results = calculate_all_capacity(performance_data, license_data)
        
        # 统计结果
        print("\n容量计算结果统计:")
        for ne_type, results in capacity_results.items():
            metric_count = len(results)
            print(f"  {ne_type}: {metric_count} 个指标")
        
    except Exception as e:
        print(f"错误: 计算容量利用率失败: {e}")
        import traceback
        traceback.print_exc()
        if not args.no_cleanup:
            cleanup_temp_dir(temp_dir)
        sys.exit(1)
    
    # 步骤5: 确定评估日期
    print("\n" + "=" * 80)
    print("步骤5: 确定评估日期")
    print("=" * 80)
    
    if args.date:
        evaluation_date = args.date
        print(f"使用指定日期: {evaluation_date}")
    else:
        evaluation_date = extract_date_from_filename(performance_files)
    
    # 步骤6: 更新Word文档
    print("\n" + "=" * 80)
    print("步骤6: 更新Word文档")
    print("=" * 80)
    
    try:
        output_path = update_word_document(
            args.template,
            capacity_results,
            license_data,
            evaluation_date,
            performance_data
        )
        
        # 如果指定了输出文件名，重命名
        if args.output:
            import shutil
            final_output = args.output
            shutil.move(output_path, final_output)
            output_path = final_output
            print(f"文档已重命名为: {output_path}")
        
    except Exception as e:
        print(f"错误: 更新Word文档失败: {e}")
        import traceback
        traceback.print_exc()
        if not args.no_cleanup:
            cleanup_temp_dir(temp_dir)
        sys.exit(1)
    
    # 步骤7: 清理临时文件
    print("\n" + "=" * 80)
    print("步骤7: 清理临时文件")
    print("=" * 80)
    
    if not args.no_cleanup:
        cleanup_temp_dir(temp_dir)
    else:
        print(f"临时文件保留在: {temp_dir}")
    
    # 完成
    print("\n" + "=" * 80)
    print("✓ 完成!")
    print("=" * 80)
    print(f"输出文件: {output_path}")
    print("\n请检查生成的报告文件。")
    
    return 0


if __name__ == '__main__':
    sys.exit(main())