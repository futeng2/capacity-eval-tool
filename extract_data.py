#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据解压和分类模块
负责解压zip文件并分类性能数据和License数据
"""

import os
import zipfile
import tempfile
import shutil
from pathlib import Path
import config


def extract_and_classify_data(input_dir, temp_dir=None):
    """
    解压并分类数据文件
    
    Args:
        input_dir: 输入数据目录路径
        temp_dir: 临时目录路径（可选，默认自动创建）
    
    Returns:
        dict: {
            'performance_files': [性能数据文件路径列表],
            'license_files': [License数据文件路径列表],
            'temp_dir': 临时目录路径
        }
    """
    # 创建临时目录
    if temp_dir is None:
        temp_dir = tempfile.mkdtemp(prefix='capacity_eval_')
    
    print(f"临时目录: {temp_dir}")
    
    performance_files = []
    license_files = []
    
    # 扫描输入目录下的所有zip文件
    input_path = Path(input_dir)
    zip_files = list(input_path.glob('*.zip'))
    
    print(f"找到 {len(zip_files)} 个zip文件")
    
    for zip_file in zip_files:
        filename = zip_file.name
        
        # 根据文件名前缀分类
        if filename.startswith(config.DATA_PREFIXES['performance']):
            # 性能数据文件
            category = 'performance'
            extract_dir = os.path.join(temp_dir, 'performance')
        elif filename.startswith(config.DATA_PREFIXES['license']):
            # License数据文件
            category = 'license'
            extract_dir = os.path.join(temp_dir, 'license')
        else:
            print(f"跳过未知类型文件: {filename}")
            continue
        
        # 创建分类目录
        if not os.path.exists(extract_dir):
            os.makedirs(extract_dir)
        
        # 解压文件
        try:
            print(f"解压 {filename}...")
            with zipfile.ZipFile(zip_file, 'r') as zf:
                zf.extractall(extract_dir)
            
            # 收集解压后的文件路径
            for root, dirs, files in os.walk(extract_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    if category == 'performance' and file.endswith('.xlsx'):
                        performance_files.append(file_path)
                    elif category == 'license' and file.endswith('.html'):
                        license_files.append(file_path)
                        
        except Exception as e:
            print(f"解压失败 {filename}: {e}")
    
    print(f"性能数据文件: {len(performance_files)} 个")
    print(f"License数据文件: {len(license_files)} 个")
    
    return {
        'performance_files': performance_files,
        'license_files': license_files,
        'temp_dir': temp_dir
    }


def get_file_type(filename):
    """
    根据文件名判断网元类型
    
    Args:
        filename: 文件名
    
    Returns:
        str: 网元类型（AMF/SMF/UPF/UDM/BSF/PCF等）
    """
    # 从文件名中提取网元类型
    for ne_type in ['AMF', 'SMF', 'UPF', 'UDM', 'BSF', 'PCF']:
        if ne_type in filename.upper():
            # PCF需要区分语音和数据
            if 'PCF' in ne_type:
                if '语音' in filename:
                    return 'PCF_VOICE'
                elif '数据' in filename:
                    return 'PCF_DATA'
                else:
                    return 'PCF'
            return ne_type
    
    return 'UNKNOWN'


def cleanup_temp_dir(temp_dir):
    """
    清理临时目录
    
    Args:
        temp_dir: 临时目录路径
    """
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
        print(f"清理临时目录: {temp_dir}")


if __name__ == '__main__':
    # 测试代码
    input_dir = r"e:\python3_prj\容量评估工具-杨雄\容量评估数据"
    result = extract_and_classify_data(input_dir)
    
    print("\n性能数据文件:")
    for f in result['performance_files']:
        print(f"  {os.path.basename(f)}")
    
    print("\nLicense数据文件:")
    for f in result['license_files'][:5]:  # 只显示前5个
        print(f"  {os.path.basename(f)}")
    
    # 清理（实际使用时根据需要决定是否清理）
    # cleanup_temp_dir(result['temp_dir'])