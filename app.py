#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
湖南电信中兴5GC核心网容量评估工具 - Streamlit界面
"""

import streamlit as st
import pandas as pd
import os
import tempfile
import zipfile
from datetime import datetime
import io

# 设置页面配置
st.set_page_config(
    page_title="湖南电信中兴5GC核心网容量评估工具",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# # 隐藏右上角菜单和Deploy按钮
# st.markdown("""
# <style>
#     /* 隐藏Deploy按钮 */
#     #MainMenu {
#         visibility: hidden;
#     }
#     /* 隐藏右上角三个点菜单 */
#     header[data-testid="stHeader"] button {
#         display: none;
#     }
#     /* 隐藏Settings按钮 */
#     button[kind="header"] {
#         display: none;
#     }
# </style>
# """, unsafe_allow_html=True)

# 导入后端模块
import config
from extract_data import cleanup_temp_dir
from performance_data import organize_performance_data
from license_data import organize_license_data
from calculate_capacity import calculate_all_capacity
from update_docx import update_word_document


def extract_uploaded_files(uploaded_files):
    """
    解压上传的文件到临时目录
    
    Args:
        uploaded_files: Streamlit上传的文件列表
        
    Returns:
        dict: {
            'performance_files': [性能数据文件路径列表],
            'license_files': [License数据文件路径列表],
            'temp_dir': 临时目录路径
        }
    """
    temp_dir = tempfile.mkdtemp(prefix='capacity_eval_')
    
    performance_files = []
    license_files = []
    
    for uploaded_file in uploaded_files:
        filename = uploaded_file.name
        
        # 创建临时文件保存上传内容
        temp_path = os.path.join(temp_dir, filename)
        with open(temp_path, 'wb') as f:
            f.write(uploaded_file.getvalue())
        
        # 根据文件名前缀分类
        if filename.startswith(config.DATA_PREFIXES['performance']):
            extract_dir = os.path.join(temp_dir, 'performance')
            category = 'performance'
        elif filename.startswith(config.DATA_PREFIXES['license']):
            extract_dir = os.path.join(temp_dir, 'license')
            category = 'license'
        else:
            continue
        
        # 创建分类目录
        if not os.path.exists(extract_dir):
            os.makedirs(extract_dir)
        
        # 解压文件
        try:
            with zipfile.ZipFile(temp_path, 'r') as zf:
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
            st.warning(f"解压失败 {filename}: {e}")
    
    return {
        'performance_files': performance_files,
        'license_files': license_files,
        'temp_dir': temp_dir
    }


def extract_date_from_filename(files_list):
    """
    从文件名中提取评估日期
    
    Args:
        files_list: 文件路径列表
    
    Returns:
        str: 日期字符串（如 "20260604"）
    """
    import re
    for file_path in files_list:
        filename = os.path.basename(file_path)
        match = re.search(r'(\d{8})\d{6}\.', filename)
        if match:
            return match.group(1)
    
    return datetime.now().strftime('%Y%m%d')


def convert_results_to_dataframe(capacity_results, license_data):
    """
    将计算结果转换为DataFrame
    
    Args:
        capacity_results: 容量计算结果字典
        license_data: License数据字典
    
    Returns:
        dict: 各网元类型的DataFrame
    """
    dfs = {}
    
    for ne_type, metrics in capacity_results.items():
        rows = []
        for metric, ne_values in metrics.items():
            for ne_name, values in ne_values.items():
                rows.append({
                    '网元类型': ne_type,
                    '网元': ne_name,
                    '指标': metric,
                    '容量': values.get('capacity', '--'),
                    '现网占用': values.get('usage', '--'),
                    '利用率': values.get('rate', '--')
                })
        
        if rows:
            dfs[ne_type] = pd.DataFrame(rows)
    
    return dfs


def main():
    # 页面标题
    st.title("📊 湖南电信中兴5GC核心网容量评估工具")
    st.markdown("---")

    # ============ 侧边栏配置 ============
    with st.sidebar:
        st.header("配置选项")
        
        # 评估日期
        evaluation_date = st.text_input(
            "评估日期",
            value=datetime.now().strftime("%Y%m%d"),
            max_chars=8,
            help="格式：YYYYMMDD"
        )
        
        # 输出文件名
        default_output = f"容量评估_{evaluation_date}.docx"
        output_filename = st.text_input(
            "输出文件名",
            value=default_output,
            help="生成的Word报告文件名"
        )
        
        st.markdown("---")
        st.markdown("**使用说明**：\n\n1. 上传数据文件\n2. 配置评估日期和输出文件名\n3. 点击「开始评估」按钮\n4. 查看结果并下载报告")

    # ============ 文件上传区域 ============
    st.header("1. 数据上传")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("性能数据")
        performance_files = st.file_uploader(
            "上传性能数据ZIP文件（性能管理-历史查询-*.zip）",
            type="zip",
            accept_multiple_files=True,
            key="performance",
            help="支持多选，可上传多个ZIP文件"
        )
        if performance_files:
            st.success(f"已上传 {len(performance_files)} 个性能数据文件")
            for f in performance_files:
                st.write(f"  - {f.name}")

    with col2:
        st.subheader("License数据")
        license_files = st.file_uploader(
            "上传License数据ZIP文件（批处理-命令执行结果-*.zip）",
            type="zip",
            accept_multiple_files=True,
            key="license",
            help="支持多选，可上传多个ZIP文件"
        )
        if license_files:
            st.success(f"已上传 {len(license_files)} 个License数据文件")
            for f in license_files:
                st.write(f"  - {f.name}")
    
    # 合并所有上传文件
    all_uploaded_files = performance_files + license_files

    # ============ 执行按钮区域 ============
    st.header("2. 执行评估")
    
    st.markdown("---")
    
    # 初始化会话状态
    if 'capacity_results' not in st.session_state:
        st.session_state['capacity_results'] = None
    if 'license_data' not in st.session_state:
        st.session_state['license_data'] = None
    if 'performance_data' not in st.session_state:
        st.session_state['performance_data'] = None
    if 'output_docx' not in st.session_state:
        st.session_state['output_docx'] = None
    if 'temp_dir' not in st.session_state:
        st.session_state['temp_dir'] = None

    # 执行按钮
    if st.button("🚀 开始容量评估", type="primary", use_container_width=True):
        if not all_uploaded_files:
            st.error("请至少上传一个数据文件！")
        else:
            # 显示进度
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            try:
                # 步骤1: 解压数据
                status_text.text("正在解压数据文件...")
                progress_bar.progress(10)
                
                data_info = extract_uploaded_files(all_uploaded_files)
                performance_file_list = data_info['performance_files']
                license_file_list = data_info['license_files']
                st.session_state['temp_dir'] = data_info['temp_dir']
                
                st.info(f"找到 {len(performance_file_list)} 个性能文件，{len(license_file_list)} 个License文件")
                
                # 步骤2: 读取性能数据
                status_text.text("正在读取性能数据...")
                progress_bar.progress(25)
                
                st.session_state['performance_data'] = organize_performance_data(performance_file_list)
                
                # 步骤3: 解析License数据
                status_text.text("正在解析License数据...")
                progress_bar.progress(40)
                
                st.session_state['license_data'] = organize_license_data(license_file_list)
                
                # 步骤4: 计算容量利用率
                status_text.text("正在计算容量利用率...")
                progress_bar.progress(65)
                
                st.session_state['capacity_results'] = calculate_all_capacity(
                    st.session_state['performance_data'],
                    st.session_state['license_data']
                )
                
                # 步骤5: 更新Word文档
                status_text.text("正在生成Word报告...")
                progress_bar.progress(85)
                
                # 使用Word模板生成报告
                template_path = os.path.join(os.path.dirname(__file__), '容量评估_20260602.docx')
                
                # 生成Word文档到内存
                output_path = update_word_document(
                    template_path,
                    st.session_state['capacity_results'],
                    st.session_state['license_data'],
                    evaluation_date,
                    st.session_state['performance_data']
                )
                
                # 读取生成的文件到内存
                with open(output_path, 'rb') as f:
                    st.session_state['output_docx'] = f.read()
                
                # 删除临时文件
                os.remove(output_path)
                
                # 完成
                progress_bar.progress(100)
                status_text.text("✅ 完成！")
                st.success("容量评估完成！")
                
            except Exception as e:
                import traceback
                st.error(f"处理失败: {e}")
                st.exception(e)
                traceback.print_exc()
                
                # 清理临时文件
                if st.session_state.get('temp_dir'):
                    cleanup_temp_dir(st.session_state['temp_dir'])

    # ============ 结果展示区域 ============
    if st.session_state.get('capacity_results'):
        st.header("3. 结果展示")
        
        dfs = convert_results_to_dataframe(
            st.session_state['capacity_results'],
            st.session_state['license_data']
        )
        
        # 使用tabs展示不同网元
        ne_types = list(dfs.keys())
        tabs = st.tabs(ne_types)
        
        for tab, ne_type in zip(tabs, ne_types):
            with tab:
                st.subheader(f"{ne_type}容量评估结果")
                st.dataframe(
                    dfs[ne_type],
                    use_container_width=True,
                    hide_index=True
                )
                
                # 添加下载按钮
                csv_data = dfs[ne_type].to_csv(index=False, encoding='utf-8-sig')
                st.download_button(
                    f"下载{ne_type}结果CSV",
                    csv_data,
                    f"{ne_type}_容量评估结果.csv",
                    mime="text/csv"
                )
        
        # 可视化展示
        st.subheader("利用率可视化")
        
        # 合并所有数据用于图表
        all_data = pd.concat(dfs.values(), ignore_index=True)
        
        # 过滤有效数据
        valid_data = all_data[all_data['利用率'] != '--']
        if not valid_data.empty:
            import plotly.express as px
            
            fig = px.bar(
                valid_data,
                x='网元',
                y='利用率',
                color='指标',
                title='各网元容量利用率对比',
                barmode='group',
                height=500
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    # ============ 报告下载区域 ============
    st.header("4. 报告下载")
    
    st.markdown("---")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.session_state.get('output_docx'):
            st.download_button(
                "📄 下载Word报告",
                st.session_state['output_docx'],
                output_filename,
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                type="primary",
                use_container_width=True
            )
        else:
            st.info("请先执行容量评估")
    
    with col2:
        if st.session_state.get('capacity_results'):
            dfs = convert_results_to_dataframe(
                st.session_state['capacity_results'],
                st.session_state['license_data']
            )
            if dfs:
                all_data = pd.concat(dfs.values(), ignore_index=True)
                csv_data = all_data.to_csv(index=False, encoding='utf-8-sig')
                st.download_button(
                    "📊 下载Excel汇总",
                    csv_data,
                    f"容量评估汇总_{evaluation_date}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
        else:
            st.info("请先执行容量评估")
    
    with col3:
        if st.button("🗑️ 清理缓存", use_container_width=True):
            # 清理会话状态
            st.session_state.clear()
            st.success("缓存已清理")
    
    # ============ 页脚信息 ============
    st.markdown("---")
    st.markdown("**支持网元**：AMF、SMF、UDM FE/BE、PCF FE/BE、NRF、BSF、SCP、CGF、UPF")


if __name__ == '__main__':
    main()