#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
容量计算逻辑模块
根据计算规则说明文档实现各网元的容量计算
"""

import pandas as pd
from datetime import datetime
import config
from performance_data import get_max_usage_time, get_pool_values_at_time
from license_data import get_license_value


def calculate_amf_capacity(performance_data, license_data):
    """
    计算AMF容量利用率（表格1）
    
    Args:
        performance_data: AMF性能数据DataFrame
        license_data: 所有License数据
    
    Returns:
        dict: {
            '5G在线用户数': {
                'AMF21': {'usage': value, 'capacity': value, 'rate': rate},
                ...
            },
            '5G基站数': {...}
        }
    """
    results = {}
    
    print("\n计算AMF容量...")
    
    # 计算两个指标
    for metric in ['5G在线用户数', '5G基站数']:
        print(f"\n指标: {metric}")
        results[metric] = {}
        
        column_name = config.PERFORMANCE_COLUMNS['AMF'][metric]
        license_name = config.LICENSE_CONFIG['AMF'][metric]['name']
        
        # 对每个Pool独立计算
        for pool_name, pool_ne_list in config.AMF_POOLS.items():
            print(f"\nPool: {pool_name}")
            
            # 找最大值时间点
            max_time = get_max_usage_time(performance_data, pool_ne_list, column_name)
            
            # 取该时间点各网元值
            ne_values = get_pool_values_at_time(performance_data, pool_ne_list, column_name, max_time)
            
            # 计算利用率
            for ne_name, usage_value in ne_values.items():
                if usage_value is None:
                    results[metric][ne_name] = {'usage': '--', 'capacity': '--', 'rate': '--'}
                    continue
                
                # 获取License授权量
                license_info = get_license_value(license_data, ne_name, license_name)
                capacity = license_info.get('授权量')
                
                if capacity is None or capacity == 0:
                    rate = 'N/A'
                else:
                    rate = f"{usage_value / capacity * 100:.2f}%"
                
                results[metric][ne_name] = {
                    'usage': usage_value,
                    'capacity': capacity if capacity else '--',
                    'rate': rate
                }
        
        # 显示部分结果
        print(f"\n{metric} 计算结果（前5个网元）:")
        for ne_name in list(results[metric].keys())[:5]:
            print(f"  {ne_name}: {results[metric][ne_name]}")
    
    return results


def calculate_smf_capacity(performance_data, license_data):
    """
    计算SMF容量利用率（表格2）
    
    Args:
        performance_data: SMF性能数据DataFrame
        license_data: 所有License数据
    
    Returns:
        dict: {
            'PGW承载数': {...},
            'SGW承载数': {...},
            '全局承载数目': {...},
            'SMF支持的会话数': {...}
        }
    """
    results = {}
    
    print("\n计算SMF容量...")
    
    # 获取所有SMF网元列表
    all_smf_ne = performance_data['网元简称'].unique().tolist()
    
    # 计算四个指标
    for metric in ['PGW承载数', 'SGW承载数', '全局承载数目', 'SMF支持的会话数']:
        print(f"\n指标: {metric}")
        results[metric] = {}
        
        column_name = config.PERFORMANCE_COLUMNS['SMF'][metric]
        
        # 对所有SMF求和找最大值时间点
        max_time = get_max_usage_time(performance_data, all_smf_ne, column_name)
        
        # 取该时间点各网元值
        ne_values = get_pool_values_at_time(performance_data, all_smf_ne, column_name, max_time)
        
        # 计算利用率
        for ne_name, usage_value in ne_values.items():
            if usage_value is None:
                results[metric][ne_name] = {'usage': '--', 'capacity': '--', 'rate': '--'}
                continue
            
            # 从License数据动态获取授权量（每个SMF网元的授权量不同）
            license_name = config.LICENSE_CONFIG['SMF'][metric]['name']
            license_info = get_license_value(license_data, ne_name, license_name)
            capacity = license_info.get('授权量')
            
            if capacity is None or capacity == 0:
                rate = 'N/A'
            else:
                rate = f"{usage_value / capacity * 100:.2f}%"
            
            results[metric][ne_name] = {
                'usage': usage_value,
                'capacity': capacity if capacity else '--',
                'rate': rate
            }
        
        # 显示部分结果
        print(f"\n{metric} 计算结果（前5个网元）:")
        for ne_name in list(results[metric].keys())[:5]:
            print(f"  {ne_name}: {results[metric][ne_name]}")
    
    return results


def calculate_udm_fe_capacity(performance_data, license_data):
    """
    计算UDM FE动态用户数容量利用率（表格3）
    
    Args:
        performance_data: UDM性能数据DataFrame
        license_data: 所有License数据
    
    Returns:
        dict: {
            '5G活动用户数': {...},
            'IMS活动用户数': {...},
            '4G活动用户数': {...}
        }
    """
    results = {}
    
    print("\n计算UDM FE容量...")
    
    # 计算三个指标
    for metric in ['5G活动用户数', 'IMS活动用户数', '4G活动用户数']:
        print(f"\n指标: {metric}")
        results[metric] = {}
        
        column_name = config.PERFORMANCE_COLUMNS['UDM'][metric]
        
        # UDM取单套最大值
        for uudr_ne, udm_ne in config.UDM_MAPPING.items():
            # 筛选该UUDR网元数据
            uudr_data = performance_data[performance_data['网元简称'] == uudr_ne]
            
            if len(uudr_data) == 0:
                print(f"  {uudr_ne} 数据缺失")
                results[metric][udm_ne] = {'usage': '--', 'capacity': '--', 'rate': '--'}
                continue
            
            # 取周期最大值
            max_value = uudr_data[column_name].max()
            usage_value = int(max_value)
            
            # 获取License授权量
            # 注意：License数据中网元名是UUDR98等，需要映射
            license_info = get_license_value(license_data, uudr_ne, metric)
            capacity = license_info.get('授权量')
            
            if capacity is None or capacity == 0:
                rate = 'N/A'
            else:
                rate = f"{usage_value / capacity * 100:.2f}%"
            
            results[metric][udm_ne] = {
                'usage': usage_value,
                'capacity': capacity if capacity else '--',
                'rate': rate
            }
        
        # 显示结果
        print(f"\n{metric} 计算结果:")
        for ne_name in results[metric]:
            print(f"  {ne_name}: {results[metric][ne_name]}")
    
    return results


def calculate_udm_be_capacity(license_data):
    """
    计算UDM BE放号用户数容量利用率（表格4）
    直接从License读取
    
    Args:
        license_data: 所有License数据
    
    Returns:
        dict: {
            '放号用户数': {
                '北方区UDR98': {...},
                ...
            }
        }
    """
    results = {}
    
    print("\n计算UDM BE容量...")
    
    metric = '放号用户数'
    results[metric] = {}
    
    # 直接从License读取
    for uudr_ne, report_ne in config.UDM_BE_MAPPING.items():
        license_info = get_license_value(license_data, uudr_ne, '总用户数')
        
        usage = license_info.get('实际使用量')
        capacity = license_info.get('授权量')
        
        if usage is None or capacity is None:
            results[metric][report_ne] = {'usage': '--', 'capacity': '--', 'rate': '--'}
        elif capacity == 0:
            rate = 'N/A'
        else:
            rate = f"{usage / capacity * 100:.2f}%"
        
        results[metric][report_ne] = {
            'usage': usage if usage else '--',
            'capacity': capacity if capacity else '--',
            'rate': rate if 'rate' in locals() else '--'
        }
    
    # 显示结果
    print(f"\n{metric} 计算结果:")
    for ne_name in results[metric]:
        print(f"  {ne_name}: {results[metric][ne_name]}")
    
    return results


def calculate_pcf_fe_capacity(performance_data, license_data):
    """
    计算PCF FE会话数容量利用率（表格5）
    按5个Pool分别计算
    
    Args:
        performance_data: PCF性能数据DataFrame
        license_data: 所有License数据
    
    Returns:
        dict: {
            '会话数': {...},
            '总会话数': {...}
        }
    """
    results = {}
    
    print("\n计算PCF FE容量...")
    
    metric = '会话数'
    results[metric] = {}
    
    column_name = config.PERFORMANCE_COLUMNS['PCF'][metric]
    
    # 对每个Pool独立计算
    for pool_name, pool_ne_list in config.PCF_POOLS.items():
        print(f"\nPool: {pool_name}")
        
        # 找最大值时间点
        max_time = get_max_usage_time(performance_data, pool_ne_list, column_name)
        
        # 取该时间点各网元值
        ne_values = get_pool_values_at_time(performance_data, pool_ne_list, column_name, max_time)
        
        # 计算利用率
        for ne_name, usage_value in ne_values.items():
            if usage_value is None:
                results[metric][ne_name] = {'usage': '--', 'capacity': '--', 'rate': '--'}
                continue
            
            # 获取License授权量
            license_info = get_license_value(license_data, ne_name, '在线会话数')
            capacity = license_info.get('授权量')
            
            if capacity is None or capacity == 0:
                rate = 'N/A'
            else:
                rate = f"{usage_value / capacity * 100:.2f}%"
            
            results[metric][ne_name] = {
                'usage': usage_value,
                'capacity': capacity if capacity else '--',
                'rate': rate
            }
    
    # 计算总会话数（最后一行）
    print("\n计算总会话数...")
    
    # 取各网元最大值之和
    total_usage = 0
    total_capacity = 0
    
    for ne_name in performance_data['网元简称'].unique():
        ne_max = performance_data[performance_data['网元简称'] == ne_name][column_name].max()
        total_usage += int(ne_max)
        
        license_info = get_license_value(license_data, ne_name, '在线会话数')
        capacity = license_info.get('授权量')
        if capacity:
            total_capacity += capacity
    
    if total_capacity == 0:
        total_rate = 'N/A'
    else:
        total_rate = f"{total_usage / total_capacity * 100:.2f}%"
    
    results['总会话数'] = {
        '总计': {
            'usage': total_usage,
            'capacity': total_capacity,
            'rate': total_rate
        }
    }
    
    # 显示部分结果
    print(f"\n{metric} 计算结果（前10个网元）:")
    for ne_name in list(results[metric].keys())[:10]:
        print(f"  {ne_name}: {results[metric][ne_name]}")
    
    print(f"\n总会话数: {results['总会话数']}")
    
    return results


def calculate_upf_capacity(performance_data, license_data):
    """
    计算UPF容量利用率（表格11）
    
    Args:
        performance_data: UPF性能数据DataFrame
        license_data: 所有License数据
    
    Returns:
        dict: {
            'UPF会话数': {...},
            'UPF吞吐量': {...}
        }
    """
    results = {}
    
    print("\n计算UPF容量...")
    
    # 获取所有UPF网元列表
    all_upf_ne = performance_data['网元简称'].unique().tolist()
    
    # 计算两个指标
    for metric in ['UPF会话数', 'UPF吞吐量']:
        print(f"\n指标: {metric}")
        results[metric] = {}
        
        column_name = config.PERFORMANCE_COLUMNS['UPF'][metric]
        
        # UPF数据粒度是15分钟，需要先按小时聚合
        if metric == 'UPF吞吐量':
            # 对吞吐量先按小时聚合（求平均或最大？这里用最大）
            performance_data_hourly = performance_data.groupby(['网元简称', '开始时间']).agg({
                column_name: 'max'
            }).reset_index()
        else:
            performance_data_hourly = performance_data
        
        # 对所有UPF求和找最大值时间点
        max_time = get_max_usage_time(performance_data_hourly, all_upf_ne, column_name)
        
        # 取该时间点各网元值
        ne_values = get_pool_values_at_time(performance_data_hourly, all_upf_ne, column_name, max_time)
        
        # 计算利用率
        for ne_name, usage_value in ne_values.items():
            if usage_value is None:
                results[metric][ne_name] = {'usage': '--', 'capacity': '--', 'rate': '--'}
                continue
            
            # 获取License授权量
            license_info = get_license_value(license_data, ne_name, metric)
            capacity = license_info.get('授权量')
            
            if capacity is None or capacity == 0:
                rate = 'N/A'
            else:
                rate = f"{usage_value / capacity * 100:.2f}%"
            
            results[metric][ne_name] = {
                'usage': usage_value,
                'capacity': capacity if capacity else '--',
                'rate': rate
            }
        
        # 显示部分结果
        print(f"\n{metric} 计算结果（前5个网元）:")
        for ne_name in list(results[metric].keys())[:5]:
            print(f"  {ne_name}: {results[metric][ne_name]}")
    
    return results


def calculate_all_capacity(performance_data_dict, license_data):
    """
    计算所有网元的容量利用率
    
    Args:
        performance_data_dict: 按网元类型组织的性能数据
        license_data: 所有License数据
    
    Returns:
        dict: 按网元类型组织的容量计算结果
    """
    all_results = {}
    
    # AMF（表格1）
    if 'AMF' in performance_data_dict:
        all_results['AMF'] = calculate_amf_capacity(performance_data_dict['AMF'], license_data)
    
    # SMF（表格2）
    if 'SMF' in performance_data_dict:
        all_results['SMF'] = calculate_smf_capacity(performance_data_dict['SMF'], license_data)
    
    # UDM FE（表格3）
    if 'UDM' in performance_data_dict:
        all_results['UDM_FE'] = calculate_udm_fe_capacity(performance_data_dict['UDM'], license_data)
    
    # UDM BE（表格4）- 直接从License读取
    all_results['UDM_BE'] = calculate_udm_be_capacity(license_data)
    
    # PCF FE（表格5）
    if 'PCF' in performance_data_dict:
        all_results['PCF_FE'] = calculate_pcf_fe_capacity(performance_data_dict['PCF'], license_data)
    
    # UPF（表格11）
    if 'UPF' in performance_data_dict:
        all_results['UPF'] = calculate_upf_capacity(performance_data_dict['UPF'], license_data)
    
    # 其他网元（NRF、BSF、CGF、PCF_BE）直接从License读取
    # 这些将在update_docx模块中处理
    
    return all_results


if __name__ == '__main__':
    # 测试代码（需要配合其他模块测试）
    print("容量计算模块已创建")