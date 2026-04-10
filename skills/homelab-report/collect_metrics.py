#!/usr/bin/env python3
"""
HomeLab Metrics Collector
整合 itest.py 和 ptest.py 的数据收集，统一输出结构化 JSON
"""

import json
import subprocess
import sys
import re
import os
from datetime import datetime, timezone

def run_script(script_path: str) -> dict:
    """运行 Python 脚本并返回 JSON 输出"""
    skill_dir = os.path.dirname(os.path.abspath(__file__))
    result = subprocess.run(
        [sys.executable, script_path],
        capture_output=True,
        text=True,
        cwd=skill_dir
    )
    if result.returncode != 0:
        print(f"Error running {script_path}: {result.stderr}", file=sys.stderr)
        return {}
    try:
        return eval(result.stdout)
    except:
        return {}

def parse_influx_data(data: dict) -> dict:
    """解析 InfluxDB 数据"""
    result = {}

    # Helper: 获取最后一个值
    def get_last_value(tables):
        if tables and tables[0] and tables[0][-1]:
            return tables[0][-1].get('value', 0)
        return None

    def get_last_record(tables):
        if tables and tables[0] and tables[0][-1]:
            return tables[0][-1]
        return {}

    # PVE-Home 数据
    if 'home_system_cpu' in data:
        rec = get_last_record(data['home_system_cpu'])
        result['pve_cpu_used'] = rec.get('value', 0)

    if 'home_cpustat_avg1' in data:
        result['pve_avg1'] = get_last_value(data['home_cpustat_avg1'])
    if 'home_cpustat_avg5' in data:
        result['pve_avg5'] = get_last_value(data['home_cpustat_avg5'])
    if 'home_cpustat_avg15' in data:
        result['pve_avg15'] = get_last_value(data['home_cpustat_avg15'])

    if 'home_memory_memtotal' in data:
        result['pve_mem_total'] = get_last_value(data['home_memory_memtotal'])
    if 'home_memory_memused' in data:
        result['pve_mem_used'] = get_last_value(data['home_memory_memused'])
    if 'home_memory_memavailable' in data:
        result['pve_mem_avail'] = get_last_value(data['home_memory_memavailable'])

    if 'home_ballooninfo_actual' in data:
        result['balloon_actual'] = get_last_value(data['home_ballooninfo_actual'])
    if 'home_ballooninfo_max_mem' in data:
        result['balloon_max'] = get_last_value(data['home_ballooninfo_max_mem'])

    if 'home_system_diskread' in data:
        result['disk_read'] = get_last_value(data['home_system_diskread'])
    if 'home_system_diskwrite' in data:
        result['disk_write'] = get_last_value(data['home_system_diskwrite'])

    if 'home_system_uptime' in data:
        uptime_sec = get_last_value(data['home_system_uptime'])
        if uptime_sec:
            days = int(uptime_sec // 86400)
            hours = int((uptime_sec % 86400) // 3600)
            result['pve_uptime'] = f"{days} days, {hours} hours"
        else:
            result['pve_uptime'] = "N/A"

    # PBS-Backup 数据
    if 'pbs_cpustat_avg5' in data:
        result['pbs_avg5'] = get_last_value(data['pbs_cpustat_avg5'])

    if 'pbs_memory_memused' in data:
        result['pbs_mem_used'] = get_last_value(data['pbs_memory_memused'])

    if 'pbs_blockstat_used' in data:
        result['pbs_disk_used'] = get_last_value(data['pbs_blockstat_used'])
    if 'pbs_blockstat_avail' in data:
        result['pbs_disk_avail'] = get_last_value(data['pbs_blockstat_avail'])

    # 计算 PBS 总容量和百分比
    if 'pbs_disk_used' in result and 'pbs_disk_avail' in result:
        used = result['pbs_disk_used'] or 0
        avail = result['pbs_disk_avail'] or 0
        total = used + avail
        result['pbs_disk_total'] = total
        result['pbs_disk_used_pct'] = round((used / total * 100), 1) if total > 0 else 0

    # 格式化内存显示 (bytes to GB)
    for key in ['pve_mem_total', 'pve_mem_used', 'pve_mem_avail', 'pbs_mem_used',
                'balloon_actual', 'balloon_max']:
        if key in result and result[key]:
            result[key] = round(result[key] / (1024**3), 1)

    for key in ['disk_read', 'disk_write']:
        if key in result and result[key]:
            result[key] = round(result[key] / (1024**2), 2)

    return result

def parse_prometheus_data(data: dict) -> dict:
    """解析 Prometheus 数据"""
    result = {}

    def get_last_value(item):
        """从 Prometheus query_range 结果中获取最后一个值"""
        try:
            if item.get('status') != 'success':
                return None
            results = item.get('data', {}).get('result', [])
            if not results:
                return None
            values = results[0].get('values', [])
            if values:
                return float(values[-1][1])
        except:
            pass
        return None

    def get_metric_value(item, metric_name):
        """获取指定 metric 的值"""
        try:
            if item.get('status') != 'success':
                return None
            results = item.get('data', {}).get('result', [])
            for r in results:
                if metric_name in r.get('metric', {}).get('name', ''):
                    values = r.get('values', [])
                    if values:
                        return float(values[-1][1])
        except:
            pass
        return None

    # 爱快路由
    if 'ikuai_network_download_speed' in data:
        val = get_last_value(data['ikuai_network_download_speed'])
        if val:
            result['download_speed'] = round(val / (1024**2), 1)  # bytes to Mbps

    if 'ikuai_network_upload_speed' in data:
        val = get_last_value(data['ikuai_network_upload_speed'])
        if val:
            result['upload_speed'] = round(val / (1024**2), 1)

    if 'ikuai_network_download_total' in data:
        val = get_last_value(data['ikuai_network_download_total'])
        if val:
            result['download_total'] = round(val / (1024**3), 2)  # bytes to GB

    if 'ikuai_network_upload_total' in data:
        val = get_last_value(data['ikuai_network_upload_total'])
        if val:
            result['upload_total'] = round(val / (1024**3), 2)

    if 'ikuai_WAN_connections' in data:
        # WAN 接口连接数（推荐）
        val = get_last_value(data['ikuai_WAN_connections'])
        result['connections'] = int(val) if val else 0
    elif 'ikuai_network_connect_count' in data:
        # 设备连接数求和（备选）
        try:
            item = data['ikuai_network_connect_count']
            if item.get('status') == 'success':
                total = 0
                for r in item.get('data', {}).get('result', []):
                    values = r.get('values', [])
                    if values:
                        total += float(values[-1][1])
                result['connections'] = int(total)
        except:
            result['connections'] = 0

    if 'ikuai_online_devices' in data:
        val = get_last_value(data['ikuai_online_devices'])
        result['online_devices'] = int(val) if val else 0

    if 'ikuai_WAN_status' in data:
        val = get_last_value(data['ikuai_WAN_status'])
        result['wan_status'] = "已连接 (Online)" if val == 1 else "断开 (Offline)"

    # TrueNAS 多存储池
    pools = {}
    if 'truenas_pool_avail' in data:
        try:
            item = data['truenas_pool_avail']
            if item.get('status') == 'success':
                for r in item.get('data', {}).get('result', []):
                    mount = r['metric'].get('mountpoint', '')
                    parts = mount.split('/')
                    if len(parts) >= 3 and parts[1] == 'mnt':
                        pool_name = parts[2]
                        values = r.get('values', [])
                        if values:
                            pools.setdefault(pool_name, {})['avail'] = float(values[-1][1])
        except:
            pass

    if 'truenas_pool_size' in data:
        try:
            item = data['truenas_pool_size']
            if item.get('status') == 'success':
                for r in item.get('data', {}).get('result', []):
                    mount = r['metric'].get('mountpoint', '')
                    parts = mount.split('/')
                    if len(parts) >= 3 and parts[1] == 'mnt':
                        pool_name = parts[2]
                        values = r.get('values', [])
                        if values:
                            pools.setdefault(pool_name, {})['size'] = float(values[-1][1])
        except:
            pass

    # 格式化池信息
    result['truenas_pools'] = []
    for pool_name, info in sorted(pools.items()):
        avail = info.get('avail', 0)
        size = info.get('size', 0)
        used_pct = ((size - avail) / size * 100) if size and size > 0 else 0
        result['truenas_pools'].append({
            'name': pool_name,
            'avail': round(avail / (1024**4), 1),  # TB
            'size': round(size / (1024**4), 1),    # TB
            'used_pct': round(used_pct, 1)
        })

    # TrueNAS 硬盘温度
    if 'NAS_hdd_temp' in data:
        try:
            item = data['NAS_hdd_temp']
            if item.get('status') == 'success':
                temps = []
                for r in item.get('data', {}).get('result', []):
                    name = r['metric'].get('__name__', '')
                    values = r.get('values', [])
                    if values:
                        temp = float(values[-1][1])
                        # 从 metric name 提取 disk ID，格式: truenas_..._smart_log_smart_disktemp_DiskID_DiskID
                        parts = name.split('_')
                        disk_id = parts[-1] if len(parts) > 0 else 'unknown'
                        temps.append({'disk': disk_id, 'temp': temp})
                if temps:
                    temps.sort(key=lambda x: x['temp'], reverse=True)
                    result['hdd_max_temp'] = temps[0]['temp']
                    result['hdd_max_disk'] = temps[0]['disk']
                    result['hdd_min_temp'] = temps[-1]['temp']
                    result['hdd_min_disk'] = temps[-1]['disk']
                    result['hdd_avg_temp'] = round(sum(t['temp'] for t in temps) / len(temps), 1)
                    result['hdd_status'] = 'PASS' if all(t['temp'] < 50 for t in temps) else 'WARN'
        except Exception as e:
            print(f"HDD temp parse error: {e}", file=sys.stderr)

    # Docker
    if 'docker_container_count' in data:
        val = get_last_value(data['docker_container_count'])
        result['containers_total'] = int(val) if val else 0
        result['containers_running'] = result['containers_total']

    if 'docker_total_cpu' in data:
        val = get_last_value(data['docker_total_cpu'])
        result['docker_total_cpu'] = round(val, 1) if val else 0

    # Docker TOP 3 CPU
    if 'docker_cpu_by_name' in data:
        try:
            item = data['docker_cpu_by_name']
            if item.get('status') == 'success':
                cpu_top = []
                for r in item.get('data', {}).get('result', []):
                    name = r['metric'].get('name', '')
                    values = r.get('values', [])
                    if values and name:
                        cpu_top.append({'name': name, 'cpu': round(float(values[-1][1]), 1)})
                cpu_top.sort(key=lambda x: x['cpu'], reverse=True)
                result['docker_cpu_top'] = cpu_top[:3]
        except:
            pass

    # Docker TOP 3 Memory
    if 'docker_mem_by_name' in data:
        try:
            item = data['docker_mem_by_name']
            if item.get('status') == 'success':
                mem_top = []
                for r in item.get('data', {}).get('result', []):
                    name = r['metric'].get('name', '')
                    values = r.get('values', [])
                    if values and name:
                        mem_top.append({'name': name, 'mem': round(float(values[-1][1]) / 1024 / 1024, 0)})
                mem_top.sort(key=lambda x: x['mem'], reverse=True)
                result['docker_mem_top'] = mem_top[:3]
        except:
            pass

    # 合并 TOP 3 CPU 和 Memory
    if result.get('docker_cpu_top') or result.get('docker_mem_top'):
        top_containers = []
        seen = set()
        # 按 CPU 排序
        for c in result.get('docker_cpu_top', []):
            if c['name'] not in seen:
                top_containers.append(c)
                seen.add(c['name'])
        # 按 Memory 排序
        for c in result.get('docker_mem_top', []):
            if c['name'] not in seen:
                top_containers.append(c)
                seen.add(c['name'])
        result['docker_top'] = top_containers[:3]

    # UPS
    if 'ups_input_voltage' in data:
        val = get_last_value(data['ups_input_voltage'])
        result['ups_voltage'] = round(val, 1) if val else 0

    if 'ups_battery_charge' in data:
        val = get_last_value(data['ups_battery_charge'])
        result['ups_battery'] = round(val, 0) if val else 0

    # Backrest
    if 'backrest_backup_status' in data:
        val = get_last_value(data['backrest_backup_status'])
        # backrest_backup_status: 2=Success, 1=进行中, 0=Failed
        result['backup_status'] = "Success" if val == 2 else ("Running" if val == 1 else "Failed")

    if 'backrest_backup_duration' in data:
        val = get_last_value(data['backrest_backup_duration'])
        if val:
            m, s = divmod(int(val), 60)
            h, m = divmod(m, 60)
            result['backup_duration'] = f"{h:02d}:{m:02d}:{s:02d}"

    if 'backrest_data_added' in data:
        # 累加所有 plan 的数据增量
        try:
            item = data['backrest_data_added']
            if item.get('status') == 'success':
                total = 0
                for r in item.get('data', {}).get('result', []):
                    values = r.get('values', [])
                    if values:
                        total += float(values[-1][1])
                result['backup_data_added'] = round(total / (1024**3), 2) if total else 0
        except:
            result['backup_data_added'] = 0

    return result

def main():
    print("📡 正在收集 HomeLab 监控数据...", file=sys.stderr)

    skill_dir = os.path.dirname(os.path.abspath(__file__))
    itest_path = os.path.join(skill_dir, "itest.py")
    ptest_path = os.path.join(skill_dir, "ptest.py")

    influx_data = run_script(itest_path)
    prometheus_data = run_script(ptest_path)

    # 解析数据
    parsed = {
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'influxdb': parse_influx_data(influx_data),
        'prometheus': parse_prometheus_data(prometheus_data)
    }

    print(json.dumps(parsed, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
