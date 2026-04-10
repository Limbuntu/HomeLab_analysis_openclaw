import requests
import time
from dotenv import load_dotenv
import os

load_dotenv()

# ============== 配置区 (按需修改) ==============
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL")

# 爱快路由配置
IKUAI_WAN_INTERFACE = "interface/wan1"  # WAN 接口名
# =============================================

# 自动计算时间：当前时间和 24 小时前
end_time = time.time()
start_time = end_time - (24 * 3600)

# ============== 查询列表 ==============
queries = []

# 爱快路由
queries.append(('ikuai_network_connect_count', f'ikuai_network_connect_count{{id=~"device/.*"}}'))
queries.append(('ikuai_network_upload_total', f'ikuai_network_upload_total_bytes{{id="{IKUAI_WAN_INTERFACE}"}}'))
queries.append(('ikuai_network_upload_speed', f'ikuai_network_upload_speed_bytes{{id="{IKUAI_WAN_INTERFACE}"}}'))
queries.append(('ikuai_WAN_status', f'ikuai_up{{id="{IKUAI_WAN_INTERFACE}"}}'))
queries.append(('ikuai_online_devices', 'ikuai_device_count'))
queries.append(('ikuai_network_download_total', f'ikuai_network_download_total_bytes{{id="{IKUAI_WAN_INTERFACE}"}}'))
queries.append(('ikuai_network_download_speed', f'ikuai_network_download_speed_bytes{{id="{IKUAI_WAN_INTERFACE}"}}'))
queries.append(('ikuai_WAN_connections', f'ikuai_network_connect_count{{id="{IKUAI_WAN_INTERFACE}"}}'))

# TrueNAS 存储
queries.append(('truenas_pool_avail', '{__name__="node_filesystem_avail_bytes",mountpoint=~"/mnt/.*",fstype="zfs"}'))
queries.append(('truenas_pool_size', '{__name__="node_filesystem_size_bytes",mountpoint=~"/mnt/.*",fstype="zfs"}'))

# NAS 硬盘温度 (TrueNAS SMART)
queries.append(('NAS_hdd_temp', '{__name__=~"truenas_.*_smart_log_smart_disktemp_.*"}'))

# Docker 容器
queries.append(('docker_container_count', 'count(container_last_seen{job="cadvisor",name!=""})'))
queries.append(('docker_total_cpu', 'sum(rate(container_cpu_usage_seconds_total{job="cadvisor",name!=""}[5m])) * 100'))
queries.append(('docker_cpu_by_name', 'topk(3, sum(rate(container_cpu_usage_seconds_total{job="cadvisor",name!=""}[5m])) by (name) * 100)'))
queries.append(('docker_mem_by_name', 'topk(3, sum(container_memory_usage_bytes{job="cadvisor",name!=""}) by (name))'))

# UPS
queries.append(('ups_input_voltage', 'network_ups_tools_input_voltage{job="nut"}'))
queries.append(('ups_battery_charge', 'network_ups_tools_battery_charge{job="nut"}'))

# Backrest 备份
queries.append(('backrest_data_added', 'backrest_backup_data_added'))
queries.append(('backrest_backup_status', 'backrest_backup_status{operation_type="backup"}'))
queries.append(('backrest_backup_duration', 'backrest_backup_duration_seconds'))

# ============== 执行查询 ==============
all_data = {}

for name, query in queries:
    params = {
        "query": query,
        "start": start_time,
        "end": end_time,
        "step": "5m"
    }
    response = requests.get(f"{PROMETHEUS_URL}/api/v1/query_range", params=params)
    data = response.json()
    all_data[name] = data

# 输出原始数据
print(all_data)
