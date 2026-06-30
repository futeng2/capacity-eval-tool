#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
容量评估工具配置文件
包含网元分组、Pool定义、License映射等配置信息
"""

# AMF Pool分组配置
AMF_POOLS = {
    'Pool_A': ['AMF21', 'AMF22', 'AMF23', 'AMF24', 'AMF29', 'AMF30', 'AMF31', 'AMF32'],
    'Pool_B': ['AMF25', 'AMF26', 'AMF27', 'AMF28']
}

# PCF Pool分组配置（5个Pool）
PCF_POOLS = {
    'Voice_POOL1': ['PCF81', 'PCF82', 'PCF83', 'PCF84', 'PCF89', 'PCF90'],
    'Voice_POOL2': ['PCF113', 'PCF114'],
    'Voice_POOL3': ['PCF117', 'PCF118', 'PCF119', 'PCF120'],
    'Data_POOL1': ['PCF85', 'PCF86', 'PCF87', 'PCF88', 'PCF111', 'PCF112'],
    'Data_POOL2': ['PCF115', 'PCF116']
}

# UDM网元映射（性能数据网元名 -> 报告中的网元名）
UDM_MAPPING = {
    'UUDR98': 'UDM91',
    'UUDR100': 'UDM93',
    'UUDR125': 'UDM121',
    'UUDR127': 'UDM123'
}

# UDM BE网元映射
UDM_BE_MAPPING = {
    'UUDR98': '北方区UDR98',
    'UUDR125': '北方区UDR125',
    'UUDR100': '南方区UDR100',
    'UUDR127': '南方区UDR127'
}

# License受控项配置
LICENSE_CONFIG = {
    'AMF': {
        '5G在线用户数': {'id': 'uMAC_Common_7201', 'name': '5G在线用户数'},
        '5G基站数': {'id': 'uMAC_AMF_7301', 'name': 'gNodeB容量'}
    },
    'SMF': {
        'PGW承载数': {'id': 'Nsmf_ResourceManage_10000001', 'name': 'PGW承载数'},
        'SGW承载数': {'id': 'Nsmf_ResourceManage_10000002', 'name': 'SGW承载数'},
        '全局承载数目': {'id': 'Nsmf_ResourceManage_10000006', 'name': '全局承载数目'},
        'SMF支持的会话数': {'id': 'Nsmf_ResourceManage_10000007', 'name': 'SMF支持的会话数'}
    }
}

# 性能指标列名映射
PERFORMANCE_COLUMNS = {
    'AMF': {
        '5G在线用户数': '平均RM-REGISTERED态用户数',
        '5G基站数': '5G基站数'
    },
    'SMF': {
        'PGW承载数': '已使用的PGW承载数',
        'SGW承载数': '已使用的SGW承载数',
        '全局承载数目': '已使用的全局承载数',
        'SMF支持的会话数': '已使用的SMF支持的会话数'
    },
    'UDM': {
        '5G活动用户数': '5G活动用户总数',
        'IMS活动用户数': 'cn.hlr.uspp$VoLTE活动用户数',
        '4G活动用户数': 'MME活动用户总数'
    },
    'PCF': {
        '会话数': '在线N7会话数峰值'
    },
    'BSF': {
        '有状态会话容量/K': '用户会话数'
    },
    'UPF': {
        'UPF会话数': '已使用的PFCP会话数',
        'UPF吞吐量': '已使用的吞吐量(Mbps)'
    }
}

# 网元名称提取正则表达式
NE_PATTERN = r'(AMF|SMF|UPF|UUDR|BSF|PCF|NRF|SCP|CG|PUDR)\d+'

# 数据文件前缀
DATA_PREFIXES = {
    'performance': '性能管理-历史查询',
    'license': '批处理-命令执行结果'
}

# 表格配置（表格编号 -> 网元类型）
TABLE_MAPPING = {
    1: 'AMF',
    2: 'SMF',
    3: 'UDM_FE',
    4: 'UDM_BE',
    5: 'PCF_FE',
    6: 'PCF_BE',
    7: 'NRF',
    8: 'BSF',
    9: 'SCP',
    10: 'CGF',
    11: 'UPF'
}

# 数值格式配置
FORMAT_CONFIG = {
    '用户数': {'usage': 'int', 'capacity': 'int', 'rate': 'float2'},
    '会话数': {'usage': 'int', 'capacity': 'int', 'rate': 'float2'},
    '承载数': {'usage': 'int', 'capacity': 'int', 'rate': 'float2'},
    '吞吐量': {'usage': 'int', 'capacity': 'int', 'rate': 'float2'},
    'QPS': {'usage': 'float1', 'capacity': 'float1', 'rate': 'float2'},
    'TPS/K': {'usage': 'float1', 'capacity': 'float1', 'rate': 'float2'},
    '会话容量/K': {'usage': 'int', 'capacity': 'int', 'rate': 'float2'}
}