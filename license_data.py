#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
License数据解析模块
负责解析HTML格式的MML命令输出，提取License信息
"""

import os
import re
from bs4 import BeautifulSoup
from collections import defaultdict
import config


def parse_license_html(file_path):
    """
    解析License HTML文件
    
    Args:
        file_path: HTML文件路径
    
    Returns:
        dict: {
            '网元简称': {
                '受控项名称': {
                    '实际使用量': value,
                    '可使用总量': value,
                    '授权量': value,
                    '使用率': value
                }
            }
        }
    """
    print(f"解析License文件: {os.path.basename(file_path)}")
    
    # 读取HTML文件
    with open(file_path, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    # 使用BeautifulSoup解析
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # 提取网元名称（从文件名或HTML内容中）
    ne_name = extract_ne_from_html(html_content)
    
    # 提取License表格数据
    license_data = {}
    
    # 查找包含License信息的pre标签
    pre_tags = soup.find_all('pre')
    
    for pre in pre_tags:
        text = pre.get_text()
        
        # 解析SHOW LICUSAGE格式（包含"受控项ID"和"实际使用量"）
        if '受控项ID' in text and '实际使用量' in text:
            lines = text.strip().split('\n')
            
            # 找到数据行（跳过表头和分隔符）
            for line in lines:
                # 跳过表头和分隔符
                if '受控项ID' in line or '---' in line or '服务类型' in line or '记录数' in line:
                    continue
                
                # 解析数据行
                parts = re.split(r'\s+', line.strip())
                
                controlled_name = ''
                controlled_name_idx = -1
                
                # 找到受控项名称（包含中文）及其位置
                for i, part in enumerate(parts):
                    if any('\u4e00' <= c <= '\u9fff' for c in part):
                        controlled_name = part
                        controlled_name_idx = i
                        break
                
                if not controlled_name:
                    continue
                
                # 从受控项名称后面提取数值
                # 不同格式处理：
                # 格式A（有服务类型前缀）：服务类型 受控项ID(非整数) 受控项名称 实际使用量 可使用总量 授权量 使用率% [临时容量]
                #   例：Nnrf_NFDiscovery NRF_001 服务发现QPS 38 6813 6813 0.55 0
                # 格式B（无服务类型前缀）：受控项ID(整数) 受控项名称 实际使用量 可使用总量 授权量 使用率%
                #   例：9001 IMS用户数 15804472 21000000 21000000 75.25
                
                # 判断格式：检查受控项名称前一个字段是否是整数（受控项ID）
                values_after_name = []
                for i in range(controlled_name_idx + 1, len(parts)):
                    part = parts[i]
                    # 跳过使用率（包含小数点的）
                    if '.' in part and part.replace('.', '').isdigit():
                        continue
                    # 收集整数
                    if part.replace('.', '').isdigit() and '.' not in part:
                        values_after_name.append(part)
                
                # 根据values_after_name的数量判断：
                # 格式A：values_after_name = [实际使用量, 可使用总量, 授权量, 临时容量] → 4个
                # 格式B：values_after_name = [实际使用量, 可使用总量, 授权量] → 3个
                # 但格式B还需要考虑受控项ID是否是整数
                
                # 检查受控项名称前是否有整数（受控项ID）
                has_integer_before_name = False
                if controlled_name_idx > 0:
                    prev_part = parts[controlled_name_idx - 1]
                    if prev_part.replace('.', '').isdigit() and '.' not in prev_part:
                        has_integer_before_name = True
                
                if len(values_after_name) >= 3:
                    # 格式A或有足够数值：直接取前3个
                    actual_usage = values_after_name[0]
                    total_available = values_after_name[1]
                    authorized = values_after_name[2]
                    
                    if authorized == 0 and total_available > 0:
                        authorized = total_available
                    
                    license_data[controlled_name] = {
                        '实际使用量': int(actual_usage),
                        '可使用总量': int(total_available),
                        '授权量': int(authorized)
                    }
                elif len(values_after_name) >= 2 and has_integer_before_name:
                    # 格式B：受控项名称前有整数ID，后面数值不足3个
                    # 可能是临时容量格式，取前2个作为实际使用量和可使用总量
                    actual_usage = values_after_name[0]
                    total_available = values_after_name[1]
                    authorized = total_available
                    
                    license_data[controlled_name] = {
                        '实际使用量': int(actual_usage),
                        '可使用总量': int(total_available),
                        '授权量': int(authorized)
                    }
        
        # 解析SHOW LICENSE格式（包含"受控项名称"和"受控项值"）
        elif '受控项名称' in text and '受控项值' in text:
            lines = text.strip().split('\n')
            
            for line in lines:
                if '受控项名称' in line or '---' in line or '记录数' in line:
                    continue
                
                parts = re.split(r'\s+', line.strip())
                
                if len(parts) >= 3:
                    # 找到包含中文的字段作为受控项名称
                    controlled_name = ''
                    value_index = -1
                    
                    for i, part in enumerate(parts):
                        if any('\u4e00' <= c <= '\u9fff' for c in part):
                            controlled_name = part
                            # 跳过受控项标识（通常是纯数字或0开头的数字），找到最后的数值（受控项值）
                            numeric_count = 0
                            for j in range(i + 1, len(parts)):
                                if parts[j].replace('.', '').isdigit():
                                    numeric_count += 1
                                    # 受控项值通常是最后一个数值
                                    value_index = j
                            break
                    
                    if controlled_name and value_index >= 0:
                        authorized_value = int(parts[value_index])
                        license_data[controlled_name] = {
                            '实际使用量': None,
                            '可使用总量': None,
                            '授权量': authorized_value
                        }
        
        # 解析CGF的LIC_CG_ACR格式（CG61-66）
        elif 'LIC_CG_ACR' in text:
            lines = text.strip().split('\n')
            
            for line in lines:
                if 'LIC_CG_ACR' in line:
                    parts = re.split(r'\s+', line.strip())
                    
                    if len(parts) >= 4:
                        controlled_name = ''
                        numeric_values = []
                        
                        for i, part in enumerate(parts):
                            if any('\u4e00' <= c <= '\u9fff' for c in part):
                                controlled_name = part
                                for j in range(i + 1, len(parts)):
                                    if parts[j].replace('.', '').isdigit():
                                        numeric_values.append(parts[j])
                        
                        if controlled_name and len(numeric_values) >= 2:
                            license_data[controlled_name] = {
                                '实际使用量': int(numeric_values[0]),
                                '可使用总量': int(numeric_values[1]),
                                '授权量': int(numeric_values[1])
                            }
        
        # 解析CGF的SHOW LICUSAGE格式（CG67-68，无标准表头）
        elif 'CGF_' in text and ('CDR' in text or 'ACR' in text):
            lines = text.strip().split('\n')
            
            for line in lines:
                if '---' in line or '记录数' in line:
                    continue
                
                parts = re.split(r'\s+', line.strip())
                
                if len(parts) >= 5:
                    controlled_name = ''
                    numeric_values = []
                    
                    for i, part in enumerate(parts):
                        if any('\u4e00' <= c <= '\u9fff' for c in part):
                            controlled_name = part
                            for j in range(i + 1, len(parts)):
                                if parts[j].replace('.', '').isdigit():
                                    numeric_values.append(parts[j])
                    
                    if controlled_name and len(numeric_values) >= 3:
                        int_values = []
                        for v in numeric_values:
                            if '.' not in v:
                                int_values.append(v)
                                if len(int_values) == 3:
                                    break
                        
                        if len(int_values) >= 3:
                            license_data[controlled_name] = {
                                '实际使用量': int(int_values[0]),
                                '可使用总量': int(int_values[1]),
                                '授权量': int(int_values[2])
                            }
    
    print(f"  网元: {ne_name}")
    print(f"  License项数: {len(license_data)}")
    
    return {ne_name: license_data}


def extract_ne_from_html(html_content):
    """
    从HTML内容或文件名中提取网元简称
    
    Args:
        html_content: HTML内容
    
    Returns:
        str: 网元简称
    """
    # 从HTML中查找网元名称（在分隔符中）
    # 格式: -----------------HN-CS-DT-RP0001B-A-5GC-ZE-AMF21-B-----------------
    match = re.search(r'-+([A-Z0-9\-]+-[A-Z]+\d+)-+', html_content)
    if match:
        full_name = match.group(1)
        # 提取简称
        ne_match = re.search(config.NE_PATTERN, full_name)
        if ne_match:
            return ne_match.group(0)
    
    return 'UNKNOWN'


def organize_license_data(license_files):
    """
    组织所有License数据
    
    Args:
        license_files: License文件列表
    
    Returns:
        dict: {
            '网元简称': {
                '受控项名称': {
                    '实际使用量': value,
                    '授权量': value
                }
            }
        }
    """
    all_license_data = {}
    
    for file_path in license_files:
        license_data = parse_license_html(file_path)
        
        # 合到总字典中
        for ne_name, data in license_data.items():
            if ne_name in all_license_data:
                # 合数据（如果同一网元有多个文件）
                for key, value in data.items():
                    if key not in all_license_data[ne_name]:
                        all_license_data[ne_name][key] = value
            else:
                all_license_data[ne_name] = data
    
    print(f"\n总License数据统计:")
    print(f"网元数量: {len(all_license_data)}")
    
    return all_license_data


def get_license_value(license_data, ne_name, controlled_name):
    """
    获取指定网元的License授权量
    
    Args:
        license_data: 所有License数据
        ne_name: 网元简称
        controlled_name: 受控项名称
    
    Returns:
        dict: {'实际使用量': value, '授权量': value}
    """
    if ne_name not in license_data:
        return {'实际使用量': None, '授权量': None}
    
    ne_license = license_data[ne_name]
    
    # 查找匹配的受控项（支持模糊匹配）
    for key, value in ne_license.items():
        if controlled_name in key or key in controlled_name:
            return value
    
    return {'实际使用量': None, '授权量': None}


def test_license_parser():
    """
    测试License解析器
    """
    # 测试单个文件
    test_file = r"e:\python3_prj\容量评估工具-杨雄\temp_mml\命令执行结果_HN-CS-DT-RP0001B-A-5GC-ZE-AMF21-B_20260604175804073.html"
    
    if os.path.exists(test_file):
        result = parse_license_html(test_file)
        print("\n解析结果:")
        for ne_name, data in result.items():
            print(f"网元: {ne_name}")
            for key, value in data.items():
                print(f"  {key}: {value}")
        
        # 测试获取指定值
        print("\n测试获取指定License:")
        amf_5g_user = get_license_value(result, 'AMF21', '5G在线用户数')
        print(f"AMF21 - 5G在线用户数: {amf_5g_user}")
        
        amf_gnodeb = get_license_value(result, 'AMF21', 'gNodeB容量')
        print(f"AMF21 - gNodeB容量: {amf_gnodeb}")
    else:
        print(f"测试文件不存在: {test_file}")


if __name__ == '__main__':
    test_license_parser()