#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
性能数据读取模块
负责读取Excel性能数据并按网元类型组织
"""

import pandas as pd
import re
from datetime import datetime
import config


def extract_ne_name(full_name):
    """
    从网元全称中提取简称
    
    Args:
        full_name: 网元全称（如 HN-CS-DT-RP0001B-A-5GC-ZE-AMF21-B）
    
    Returns:
        str: 网元简称（如 AMF21）
    """
    match = re.search(config.NE_PATTERN, full_name)
    if match:
        return match.group(0)
    return full_name


def read_performance_data(file_path, ne_type):
    """
    读取性能数据Excel文件
    
    Args:
        file_path: Excel文件路径
        ne_type: 网元类型（AMF/SMF/UPF/UDM/BSF/PCF等）
    
    Returns:
        DataFrame: 性能数据
    """
    print(f"读取性能数据: {os.path.basename(file_path)}")
    
    # 读取Excel
    df = pd.read_excel(file_path)
    
    # 提取网元简称
    if '网元' in df.columns:
        df['网元简称'] = df['网元'].apply(extract_ne_name)
    
    # 转换时间列
    if '开始时间' in df.columns:
        df['开始时间'] = pd.to_datetime(df['开始时间'])
        df['小时'] = df['开始时间'].dt.hour
    
    print(f"  数据行数: {len(df)}")
    print(f"  网元列表: {df['网元简称'].unique().tolist()[:5]}...")
    
    return df


def organize_performance_data(performance_files):
    """
    组织所有性能数据
    
    Args:
        performance_files: 性能数据文件列表
    
    Returns:
        dict: 按网元类型组织的性能数据 {
            'AMF': DataFrame,
            'SMF': DataFrame,
            ...
        }
    """
    performance_data = {}
    
    for file_path in performance_files:
        filename = os.path.basename(file_path)
        ne_type = get_ne_type_from_filename(filename)
        
        if ne_type == 'UNKNOWN':
            print(f"跳过未知类型: {filename}")
            continue
        
        # PCF语音和数据需要合并
        if ne_type in ['PCF_VOICE', 'PCF_DATA']:
            if 'PCF' not in performance_data:
                performance_data['PCF'] = pd.DataFrame()
            
            df = read_performance_data(file_path, 'PCF')
            performance_data['PCF'] = pd.concat([performance_data['PCF'], df], ignore_index=True)
        else:
            if ne_type not in performance_data:
                performance_data[ne_type] = pd.DataFrame()
            
            df = read_performance_data(file_path, ne_type)
            performance_data[ne_type] = pd.concat([performance_data[ne_type], df], ignore_index=True)
    
    # PCF去重（语音和数据文件有重叠）
    if 'PCF' in performance_data:
        # 按时间和网元去重，保留最新数据
        performance_data['PCF'] = performance_data['PCF'].drop_duplicates(
            subset=['开始时间', '网元简称'],
            keep='last'
        )
        print(f"PCF去重后数据行数: {len(performance_data['PCF'])}")
    
    return performance_data


def get_ne_type_from_filename(filename):
    """
    从文件名提取网元类型
    
    Args:
        filename: 文件名
    
    Returns:
        str: 网元类型
    """
    # 文件名格式: 性能管理-历史查询-AMF容量评估-ztelx-20260604171347.xlsx
    # 由于Windows编码问题，尝试多种方式识别
    
    import re
    
    # 方式1：直接匹配中文（如果编码正常）
    for ne_type in ['AMF', 'SMF', 'UPF', 'UDM', 'BSF', 'PCF']:
        if f'{ne_type}容量评估' in filename:
            if ne_type == 'PCF':
                if '语音' in filename:
                    return 'PCF_VOICE'
                elif '数据' in filename:
                    return 'PCF_DATA'
            return ne_type
    
    # 方式2：使用正则表达式匹配（处理编码问题）
    # 匹配模式: 网元类型 + 任意字符(乱码) + -ztelx
    match = re.search(r'(AMF|SMF|UPF|UDM|BSF|PCF)[^-]*-ztelx', filename, re.IGNORECASE)
    if match:
        ne_type = match.group(1).upper()
        if ne_type == 'PCF':
            # 尝试识别语音/数据（通过乱码特征）
            if '╙∩╥⌠' in filename:
                return 'PCF_VOICE'
            elif '╩²╛▌' in filename:
                return 'PCF_DATA'
        return ne_type
    
    return 'UNKNOWN'


def get_max_usage_time(data, pool_ne_list, column_name):
    """
    找出Pool求和最大值的时间点
    
    Args:
        data: 性能数据DataFrame
        pool_ne_list: Pool内网元列表
        column_name: 指标列名
    
    Returns:
        datetime: 最大值时间点
    """
    # 筛选Pool内网元数据
    pool_data = data[data['网元简称'].isin(pool_ne_list)]
    
    # 按时间求和
    time_sum = pool_data.groupby('开始时间')[column_name].sum()
    
    # 找最大值时间点
    max_time = time_sum.idxmax()
    max_value = time_sum.max()
    
    print(f"  Pool {pool_ne_list[0]}... 最大值时间: {max_time}, 值: {max_value}")
    
    return max_time


def get_pool_values_at_time(data, pool_ne_list, column_name, target_time):
    """
    获取指定时间点Pool内各网元的值
    
    Args:
        data: 性能数据DataFrame
        pool_ne_list: Pool内网元列表
        column_name: 指标列名
        target_time: 目标时间点
    
    Returns:
        dict: {网元简称: 值}
    """
    # 筛选指定时间点的数据
    time_data = data[data['开始时间'] == target_time]
    
    # 筛选Pool内网元
    pool_data = time_data[time_data['网元简称'].isin(pool_ne_list)]
    
    # 提取各网元值
    values = {}
    for ne in pool_ne_list:
        ne_value = pool_data[pool_data['网元简称'] == ne][column_name]
        if len(ne_value) > 0:
            values[ne] = int(ne_value.iloc[0])
        else:
            values[ne] = None
    
    return values


import os  # 在文件开头添加import


if __name__ == '__main__':
    # 测试代码
    import extract_data
    
    input_dir = r"e:\python3_prj\容量评估工具-杨雄\容量评估数据"
    result = extract_data.extract_and_classify_data(input_dir)
    
    performance_data = organize_performance_data(result['performance_files'])
    
    print("\n性能数据统计:")
    for ne_type, df in performance_data.items():
        print(f"{ne_type}: {len(df)} 行")
        print(f"  列名: {df.columns.tolist()[:5]}")
    
    # 测试AMF Pool计算
    if 'AMF' in performance_data:
        print("\n测试AMF Pool A计算:")
        pool_a = config.AMF_POOLS['Pool_A']
        max_time = get_max_usage_time(performance_data['AMF'], pool_a, '平均RM-REGISTERED态用户数')
        values = get_pool_values_at_time(performance_data['AMF'], pool_a, '平均RM-REGISTERED态用户数', max_time)
        print(f"Pool A各网元值: {values}")