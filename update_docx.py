#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Word文档更新模块
负责读取Word模板，根据计算结果更新表格，保存为新文件
"""

from docx import Document
import os
import config


def update_word_document(docx_path, capacity_results, license_data, evaluation_date, performance_data_dict=None):
    """
    更新Word文档
    
    Args:
        docx_path: Word模板文件路径
        capacity_results: 容量计算结果字典
        license_data: License数据字典
        evaluation_date: 评估日期字符串（如 "20260602"）
        performance_data_dict: 性能数据字典（用于BSF等需要性能数据的网元）
    
    Returns:
        str: 生成的文件路径
    """
    if performance_data_dict is None:
        performance_data_dict = {}
    print(f"\n更新Word文档: {docx_path}")
    print(f"评估日期: {evaluation_date}")
    
    # 读取模板文档
    doc = Document(docx_path)
    
    # 更新日期标题（将"6月2日"替换为实际日期）
    update_date_headers(doc, evaluation_date)
    
    # 逐个表格更新
    for table_idx, table in enumerate(doc.tables):
        table_num = table_idx + 1
        print(f"\n处理表格 {table_num} ({config.TABLE_MAPPING.get(table_num, 'UNKNOWN')})...")
        
        if table_num == 1:
            # AMF表格
            update_amf_table(table, capacity_results, license_data)
        
        elif table_num == 2:
            # SMF表格
            update_smf_table(table, capacity_results, license_data)
        
        elif table_num == 3:
            # UDM FE表格
            update_udm_fe_table(table, capacity_results, license_data)
        
        elif table_num == 4:
            # UDM BE表格
            update_udm_be_table(table, license_data)
        
        elif table_num == 5:
            # PCF FE表格
            update_pcf_fe_table(table, capacity_results, license_data)
        
        elif table_num == 6:
            # PCF BE表格
            update_pcf_be_table(table, license_data)
        
        elif table_num == 7:
            # NRF表格
            update_nrf_table(table, license_data)
        
        elif table_num == 8:
            # BSF表格
            update_bsf_table(table, license_data, performance_data_dict)
        
        elif table_num == 9:
            # SCP表格
            update_scp_table(table, license_data)
        
        elif table_num == 10:
            # CGF表格
            update_cgf_table(table, license_data)
        
        elif table_num == 11:
            # UPF表格
            update_upf_table(table, capacity_results, license_data)
    
    # 生成输出文件名
    output_dir = os.path.dirname(docx_path)
    output_filename = f"容量评估_{evaluation_date}.docx"
    output_path = os.path.join(output_dir, output_filename)
    
    # 保存文档
    doc.save(output_path)
    print(f"\n文档已保存: {output_path}")
    
    return output_path


def update_date_headers(doc, evaluation_date):
    """
    更新文档中的日期标题
    
    Args:
        doc: Word文档对象
        evaluation_date: 评估日期（如 "20260602"）
    """
    # 转换日期格式: "20260602" -> "6月2日"
    year = evaluation_date[:4]
    month = evaluation_date[4:6]
    day = evaluation_date[6:8]
    new_date_str = f"{month.lstrip('0')}月{day.lstrip('0')}日"
    
    # 更新所有表格的标题行
    for table in doc.tables:
        if len(table.rows) > 0:
            # 第0行包含日期标题
            header_row = table.rows[0]
            for cell in header_row.cells:
                # 替换"6月2日"为新日期
                if "6月2日" in cell.text:
                    # 保留原有格式，只替换日期
                    cell.text = cell.text.replace("6月2日", new_date_str)


def update_table_cell(table, row_idx, col_idx, value):
    """
    更新表格单元格
    
    Args:
        table: 表格对象
        row_idx: 行索引
        col_idx: 列索引
        value: 要填入的值
    """
    if row_idx < len(table.rows) and col_idx < len(table.columns):
        cell = table.rows[row_idx].cells[col_idx]
        
        # 根据值类型格式化
        if isinstance(value, int):
            cell.text = str(value)
        elif isinstance(value, float):
            cell.text = f"{value:.2f}"
        elif isinstance(value, str):
            cell.text = value
        else:
            cell.text = str(value) if value else "--"


def update_amf_table(table, capacity_results, license_data):
    """
    更新AMF表格（表格1）
    
    列结构（列索引从0开始）:
    - 列0: 控制项
    - 列1: 容量（待填充）
    - 列2: 网元
    - 列3: 5月6日 现网占用
    - 列4: 5月6日 利用率%
    - 列5: 6月2日 现网占用（待填充）
    - 列6: 6月2日 利用率%（待填充）
    """
    if 'AMF' not in capacity_results:
        print("  AMF计算结果缺失")
        return
    
    amf_results = capacity_results['AMF']
    
    # 更新5G在线用户数部分（行2-13）
    if '5G在线用户数' in amf_results:
        user_results = amf_results['5G在线用户数']
        
        for row_idx in range(2, 14):  # 行2-13
            # 获取网元名称（列索引2）
            ne_name = table.rows[row_idx].cells[2].text.strip()
            
            if ne_name in user_results:
                result = user_results[ne_name]
                
                # 列1: 容量
                update_table_cell(table, row_idx, 1, result['capacity'])
                
                # 列5: 现网占用
                update_table_cell(table, row_idx, 5, result['usage'])
                
                # 列6: 利用率
                update_table_cell(table, row_idx, 6, result['rate'])
    
    # 更新5G基站数部分（行14-25）
    if '5G基站数' in amf_results:
        gnodeb_results = amf_results['5G基站数']
        
        for row_idx in range(14, 26):  # 行14-25
            # 获取网元名称
            ne_name = table.rows[row_idx].cells[2].text.strip()
            
            if ne_name in gnodeb_results:
                result = gnodeb_results[ne_name]
                
                # 第2列: 容量
                update_table_cell(table, row_idx, 1, result['capacity'])
                
                # 第6列: 现网占用
                update_table_cell(table, row_idx, 5, result['usage'])
                
                # 第7列: 利用率
                update_table_cell(table, row_idx, 6, result['rate'])
    
    print(f"  AMF表格已更新")


def update_smf_table(table, capacity_results, license_data):
    """
    更新SMF表格（表格2）
    
    行结构:
    - 行2-21: PGW承载数
    - 行22-41: SGW承载数
    - 行42-61: 全局承载数目
    - 行62-81: SMF支持的会话数
    """
    if 'SMF' not in capacity_results:
        print("  SMF计算结果缺失")
        return
    
    smf_results = capacity_results['SMF']
    
    # 定义指标和对应的行范围
    metrics_rows = {
        'PGW承载数': (2, 22),
        'SGW承载数': (22, 42),
        '全局承载数目': (42, 62),
        'SMF支持的会话数': (62, 82)
    }
    
    for metric, (start_row, end_row) in metrics_rows.items():
        if metric in smf_results:
            metric_results = smf_results[metric]
            
            for row_idx in range(start_row, end_row):
                # 获取网元名称
                ne_name = table.rows[row_idx].cells[2].text.strip()
                
                if ne_name in metric_results:
                    result = metric_results[ne_name]
                    
                    # 第2列: 容量
                    update_table_cell(table, row_idx, 1, result['capacity'])
                    
                    # 第6列: 现网占用
                    update_table_cell(table, row_idx, 5, result['usage'])
                    
                    # 第7列: 利用率
                    update_table_cell(table, row_idx, 6, result['rate'])
    
    print(f"  SMF表格已更新")


def update_udm_fe_table(table, capacity_results, license_data):
    """
    更新UDM FE表格（表格3）
    
    列结构（列索引从0开始，表格有8列）:
    - 列0: 控制项1
    - 列1: 控制项2（子项）
    - 列2: 容量（待填充）
    - 列3: 网元
    - 列4: 5月6日 现网占用
    - 列5: 5月6日 利用率%
    - 列6: 6月2日 现网占用（待填充）
    - 列7: 6月2日 利用率%（待填充）
    """
    if 'UDM_FE' not in capacity_results:
        print("  UDM FE计算结果缺失")
        return
    
    udm_fe_results = capacity_results['UDM_FE']
    
    # 定义指标和对应的行范围
    metrics_rows = {
        '5G活动用户数': (2, 6),
        'IMS活动用户数': (6, 10),
        '4G活动用户数': (10, 14)
    }
    
    for metric, (start_row, end_row) in metrics_rows.items():
        if metric in udm_fe_results:
            metric_results = udm_fe_results[metric]
            
            for row_idx in range(start_row, end_row):
                # 获取网元名称（列索引3）
                ne_name = table.rows[row_idx].cells[3].text.strip()
                
                # 网元名称映射（表格中的名称 -> 结果中的名称）
                # 表格中显示为"北方区UDM91"等，结果中为"UDM91"
                ne_name_short = ne_name.replace('北方区', '').replace('南方区', '')
                
                if ne_name_short in metric_results:
                    result = metric_results[ne_name_short]
                    
                    # 列2: 容量
                    update_table_cell(table, row_idx, 2, result['capacity'])
                    
                    # 列6: 现网占用
                    update_table_cell(table, row_idx, 6, result['usage'])
                    
                    # 列7: 利用率
                    update_table_cell(table, row_idx, 7, result['rate'])
    
    print(f"  UDM FE表格已更新")


def update_udm_be_table(table, license_data):
    """
    更新UDM BE表格（表格4）
    直接从License读取数据
    """
    # 定义网元名称映射（报告中的名称 -> License中的名称）
    ne_mapping = {
        '北方区UDR98': 'UUDR98',
        '北方区UDR125': 'UUDR125',
        '南方区UDR100': 'UUDR100',
        '南方区UDR127': 'UUDR127'
    }
    
    # 行2-5
    for row_idx in range(2, 6):
        # 获取网元名称
        ne_name_report = table.rows[row_idx].cells[2].text.strip()
        
        if ne_name_report in ne_mapping:
            ne_name_license = ne_mapping[ne_name_report]
            
            # 从License获取数据
            if ne_name_license in license_data:
                ne_license = license_data[ne_name_license]
                
                # 查找"总用户数"相关项
                for key, value in ne_license.items():
                    if '总用户数' in key or '放号用户数' in key or '用户数' in key:
                        usage = value.get('实际使用量')
                        capacity = value.get('授权量')
                        
                        if usage and capacity:
                            # 第2列: 容量
                            update_table_cell(table, row_idx, 1, capacity)
                            
                            # 第6列: 现网占用
                            update_table_cell(table, row_idx, 5, usage)
                            
                            # 第7列: 利用率
                            if capacity > 0:
                                rate = f"{usage / capacity * 100:.2f}%"
                                update_table_cell(table, row_idx, 6, rate)
                        break
    
    print(f"  UDM BE表格已更新")


def update_pcf_fe_table(table, capacity_results, license_data):
    """
    更新PCF FE表格（表格5）
    
    行结构:
    - 行2-21: 各网元会话数
    - 行22: 总会话数
    """
    if 'PCF_FE' not in capacity_results:
        print("  PCF FE计算结果缺失")
        return
    
    pcf_fe_results = capacity_results['PCF_FE']
    
    # 更新各网元会话数（行2-21）
    if '会话数' in pcf_fe_results:
        session_results = pcf_fe_results['会话数']
        
        for row_idx in range(2, 22):
            # 获取网元名称
            ne_name = table.rows[row_idx].cells[2].text.strip()
            
            if ne_name in session_results:
                result = session_results[ne_name]
                
                # 第2列: 容量
                update_table_cell(table, row_idx, 1, result['capacity'])
                
                # 第6列: 现网占用
                update_table_cell(table, row_idx, 5, result['usage'])
                
                # 第7列: 利用率
                update_table_cell(table, row_idx, 6, result['rate'])
    
    # 更新总会话数（行22）
    if '总会话数' in pcf_fe_results:
        total_result = pcf_fe_results['总会话数']['总计']
        
        # 第2列: 容量
        update_table_cell(table, 22, 1, total_result['capacity'])
        
        # 第6列: 现网占用
        update_table_cell(table, 22, 5, total_result['usage'])
        
        # 第7列: 利用率
        update_table_cell(table, 22, 6, total_result['rate'])
    
    print(f"  PCF FE表格已更新")


def update_pcf_be_table(table, license_data):
    """
    更新PCF BE表格（表格6）
    直接从License读取数据
    """
    # 行2-3: PUDR105, PUDR106
    for row_idx in range(2, 4):
        # 获取网元名称
        ne_name = table.rows[row_idx].cells[2].text.strip()
        
        if ne_name in license_data:
            ne_license = license_data[ne_name]
            
            # 查找"总用户数"或"放号用户数"相关项
            for key, value in ne_license.items():
                if '总用户数' in key or '放号用户数' in key or '用户数' in key:
                    usage = value.get('实际使用量')
                    capacity = value.get('授权量')
                    
                    if usage and capacity:
                        # 第2列: 容量
                        update_table_cell(table, row_idx, 1, capacity)
                        
                        # 第6列: 现网占用
                        update_table_cell(table, row_idx, 5, usage)
                        
                        # 第7列: 利用率
                        if capacity > 0:
                            rate = f"{usage / capacity * 100:.2f}%"
                            update_table_cell(table, row_idx, 6, rate)
                    break
    
    print(f"  PCF BE表格已更新")


def update_nrf_table(table, license_data):
    """
    更新NRF表格（表格7）
    直接从License读取数据
    """
    # 行2-3: NRF141, NRF142
    for row_idx in range(2, 4):
        # 获取网元名称
        ne_name = table.rows[row_idx].cells[2].text.strip()
        
        if ne_name in license_data:
            ne_license = license_data[ne_name]
            
            # 查找服务发现QPS项
            for key, value in ne_license.items():
                if '服务发现' in key:
                    usage = value.get('实际使用量')
                    capacity = value.get('授权量')
                    
                    if usage is not None and capacity is not None:
                        # 第2列: 容量
                        update_table_cell(table, row_idx, 1, capacity)
                        
                        # 第6列: 现网占用
                        update_table_cell(table, row_idx, 5, usage)
                        
                        # 第7列: 利用率
                        if capacity > 0:
                            rate = f"{usage / capacity * 100:.2f}%"
                            update_table_cell(table, row_idx, 6, rate)
                    break
    
    print(f"  NRF表格已更新")


def update_bsf_table(table, license_data, performance_data_dict):
    """
    更新BSF表格（表格8）
    现网占用从性能数据获取（用户会话数），容量从License获取（系统有状态会话容量/K）
    表格单位是K，需要转换
    """
    # 行2-3: BSF151, BSF152
    for row_idx in range(2, 4):
        # 获取网元名称
        ne_name = table.rows[row_idx].cells[2].text.strip()
        
        # 从性能数据获取用户会话数（最大值）
        usage = None
        if 'BSF' in performance_data_dict:
            bsf_data = performance_data_dict['BSF']
            if ne_name in bsf_data['网元简称'].values:
                ne_rows = bsf_data[bsf_data['网元简称'] == ne_name]
                if '用户会话数' in ne_rows.columns:
                    usage = int(ne_rows['用户会话数'].max())
        
        # 从License获取容量（系统有状态会话容量/K）
        capacity = None
        if ne_name in license_data:
            ne_license = license_data[ne_name]
            for key, value in ne_license.items():
                if '有状态会话容量' in key:
                    capacity = value.get('授权量')
                    break
        
        if usage is not None and capacity is not None:
            # 表格单位是K，需要转换
            usage_k = usage // 1000
            capacity_k = capacity
            
            # 第2列: 容量
            update_table_cell(table, row_idx, 1, capacity_k)
            
            # 第6列: 现网占用
            update_table_cell(table, row_idx, 5, usage_k)
            
            # 第7列: 利用率
            if capacity > 0:
                rate = f"{usage_k / capacity_k * 100:.2f}%"
                update_table_cell(table, row_idx, 6, rate)
    
    print(f"  BSF表格已更新")


def update_scp_table(table, license_data):
    """
    更新SCP表格（表格9）
    直接从License读取数据
    """
    # 行2-3: SCP161, SCP162
    for row_idx in range(2, 4):
        # 获取网元名称
        ne_name = table.rows[row_idx].cells[2].text.strip()
        
        if ne_name in license_data:
            ne_license = license_data[ne_name]
            
            # 查找TPS相关项
            for key, value in ne_license.items():
                if 'TPS' in key or '处理能力' in key:
                    usage = value.get('实际使用量')
                    capacity = value.get('授权量')
                    
                    if usage and capacity:
                        # 第2列: 容量
                        update_table_cell(table, row_idx, 1, capacity)
                        
                        # 第6列: 现网占用
                        update_table_cell(table, row_idx, 5, usage)
                        
                        # 第7列: 利用率
                        if capacity > 0:
                            rate = f"{usage / capacity * 100:.2f}%"
                            update_table_cell(table, row_idx, 6, rate)
                    break
    
    print(f"  SCP表格已更新")


def update_cgf_table(table, license_data):
    """
    更新CGF表格（表格10）
    CG61-66: 使用LIC_CG_ACR格式
    CG67-68: 使用SHOW LICUSAGE格式（最大处理能力(SBI:CDR/秒)）
    """
    # 行2-9: CG61-CG68
    for row_idx in range(2, 10):
        # 获取网元名称
        ne_name = table.rows[row_idx].cells[2].text.strip()
        
        if ne_name in license_data:
            ne_license = license_data[ne_name]
            
            usage = None
            capacity = None
            
            # CG67-68: 使用SBI:CDR行
            if ne_name in ['CG67', 'CG68']:
                for key, value in ne_license.items():
                    if 'SBI' in key and 'CDR' in key:
                        usage = value.get('实际使用量')
                        capacity = value.get('授权量')
                        break
            
            # CG61-66: 使用处理能力行（LIC_CG_ACR格式）
            if usage is None and capacity is None:
                for key, value in ne_license.items():
                    if '处理能力' in key:
                        usage = value.get('实际使用量')
                        capacity = value.get('授权量')
                        break
            
            if usage is not None and capacity is not None:
                # 第2列: 容量
                update_table_cell(table, row_idx, 1, capacity)
                
                # 第6列: 现网占用
                update_table_cell(table, row_idx, 5, usage)
                
                # 第7列: 利用率
                if capacity > 0:
                    rate = f"{usage / capacity * 100:.2f}%"
                    update_table_cell(table, row_idx, 6, rate)
    
    print(f"  CGF表格已更新")


def update_upf_table(table, capacity_results, license_data):
    """
    更新UPF表格（表格11）
    
    行结构:
    - 行2-27: UPF会话数
    - 行28-53: UPF吞吐量
    """
    if 'UPF' not in capacity_results:
        print("  UPF计算结果缺失")
        return
    
    upf_results = capacity_results['UPF']
    
    # 更新UPF会话数（行2-27）
    if 'UPF会话数' in upf_results:
        session_results = upf_results['UPF会话数']
        
        for row_idx in range(2, 28):
            # 获取网元名称
            ne_name = table.rows[row_idx].cells[2].text.strip()
            
            if ne_name in session_results:
                result = session_results[ne_name]
                
                # 第2列: 容量
                update_table_cell(table, row_idx, 1, result['capacity'])
                
                # 第6列: 现网占用
                update_table_cell(table, row_idx, 5, result['usage'])
                
                # 第7列: 利用率
                update_table_cell(table, row_idx, 6, result['rate'])
    
    # 更新UPF吞吐量（行28-53）
    if 'UPF吞吐量' in upf_results:
        throughput_results = upf_results['UPF吞吐量']
        
        for row_idx in range(28, 54):
            # 获取网元名称
            ne_name = table.rows[row_idx].cells[2].text.strip()
            
            if ne_name in throughput_results:
                result = throughput_results[ne_name]
                
                # 第2列: 容量
                update_table_cell(table, row_idx, 1, result['capacity'])
                
                # 第6列: 现网占用
                update_table_cell(table, row_idx, 5, result['usage'])
                
                # 第7列: 利用率
                update_table_cell(table, row_idx, 6, result['rate'])
    
    print(f"  UPF表格已更新")


if __name__ == '__main__':
    # 测试代码
    print("Word文档更新模块已创建")