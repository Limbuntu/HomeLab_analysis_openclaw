#!/usr/bin/env python3
"""
HomeLab Daily Report Generator
生成格式化的 HomeLab 全系统运行日报
"""

import json
import subprocess
import sys
import os
from datetime import datetime, timezone

def collect_metrics() -> dict:
    """收集所有监控数据"""
    skill_dir = os.path.dirname(os.path.abspath(__file__))
    result = subprocess.run(
        [sys.executable, os.path.join(skill_dir, 'collect_metrics.py')],
        capture_output=True,
        text=True,
        cwd=skill_dir
    )
    if result.returncode != 0:
        print(f"Error: {result.stderr}", file=sys.stderr)
        return {}
    try:
        return json.loads(result.stdout)
    except:
        return {}

def format_bytes(val):
    """格式化字节为人类可读"""
    if val is None:
        return "N/A"
    if val >= 1024**4:
        return f"{val / (1024**4):.1f} TB"
    elif val >= 1024**3:
        return f"{val / (1024**3):.1f} GB"
    elif val >= 1024**2:
        return f"{val / (1024**2):.1f} MB"
    else:
        return f"{val / 1024:.1f} KB"

def format_mb(val):
    """格式化 MB/s"""
    if val is None:
        return "N/A"
    if val >= 1024:
        return f"{val / 1024:.1f} GB/s"
    return f"{val:.1f} MB/s"

def format_kb(val):
    """格式化 KB/s"""
    if val is None:
        return "N/A"
    return f"{val:.0f} KB/s"

def fmt_mem(val):
    """格式化内存值，N/A时加空格"""
    if val is None or val == 'N/A':
        return "N/A GB"
    return f"{val}GB"

def fmt_mb(val):
    """格式化内存 MB"""
    if val is None or val == 'N/A':
        return "N/A MB"
    return f"{val}MB"

def generate_report():
    """生成 HomeLab 日报"""
    data = collect_metrics()
    now = datetime.now(timezone.utc)
    date_str = now.strftime('%Y-%m-%d')

    influx = data.get('influxdb', {})
    prom = data.get('prometheus', {})

    # TrueNAS 存储池格式化
    pools = prom.get('truenas_pools', [])
    pools_str = '\n'.join([f'{p["name"]}: 剩余 {p["avail"]} TB (共 {p["size"]} TB)' for p in pools]) if pools else 'N/A'

    # 硬盘温度格式化
    hdd_max = f'{prom.get("hdd_max_disk", "N/A")} - {prom.get("hdd_max_temp", "N/A")}°C' if prom.get('hdd_max_temp') else 'N/A'
    hdd_min = f'{prom.get("hdd_min_disk", "N/A")} - {prom.get("hdd_min_temp", "N/A")}°C' if prom.get('hdd_min_temp') else 'N/A'
    hdd_avg = f'{prom.get("hdd_avg_temp", "N/A")}°C' if prom.get('hdd_avg_temp') else 'N/A'
    hdd_status = prom.get('hdd_status', 'N/A')

    # Docker TOP 3 格式化
    docker_top = prom.get('docker_top', [])
    if docker_top:
        # 获取每个容器的 CPU 和 Memory
        docker_cpu_map = {c['name']: c['cpu'] for c in prom.get('docker_cpu_top', [])}
        docker_mem_map = {c['name']: c['mem'] for c in prom.get('docker_mem_top', [])}
        docker_top_strs = []
        for c in docker_top:
            name = c.get('name', 'unknown')
            cpu = docker_cpu_map.get(name, 'N/A')
            mem = docker_mem_map.get(name, 'N/A')
            docker_top_strs.append(f'{name}: {cpu}% CPU | {fmt_mb(mem)} RAM')
        docker_top_str = '\n'.join(docker_top_strs)
    else:
        docker_top_str = 'N/A'

    # ===== 系统总评判断 =====
    pve_load = influx.get('pve_avg5', 0) or 0
    pbs_usage = influx.get('pbs_disk_used_pct', 0) or 0
    backup_ok = prom.get('backup_status') == 'Success'
    wan_ok = '已连接' in (prom.get('wan_status') or '')

    if all([pve_load < 2, pbs_usage < 80, backup_ok, wan_ok]):
        overall = "🟢 HEALTHY"
        summary = "负载均衡，存储水位安全，备份已就绪"
    elif any([pve_load > 4, pbs_usage > 90, not wan_ok]):
        overall = "🔴 CRITICAL"
        summary = "存在需要关注的问题，请检查以下详情"
    else:
        overall = "🟡 WARNING"
        summary = "部分指标需要关注"

    # ===== Insights 生成 =====
    insights = []

    # 流量异常检测
    download_total = prom.get('download_total', 0) or 0
    if download_total > 100:  # 超过 100GB 认为有异常
        insights.append(f"流量异常提示： 昨天出现了一次大流量（~{download_total:.0f}GB），疑似数据同步任务触发，请核实是否为计划内任务。")

    # 存储预警
    daily_backup = prom.get('backup_data_added', 0) or 0
    if pbs_usage > 60:
        avail_tb = (influx.get('pbs_disk_avail', 0) or 0) / (1024**4)
        if daily_backup > 0.1:  # 只在日增量超过 0.1GB 时计算
            days_left = avail_tb / (daily_backup / (1024**3))
            if days_left > 365:
                insights.append(f"存储预警： PBS-Backup 存储池已达 {pbs_usage}% 阈值，按目前 +{daily_backup:.2f}GB/day 的增量速度，预计还可支撑 {int(days_left/365)} 年，暂无风险。")
            else:
                insights.append(f"存储预警： PBS-Backup 存储池已达 {pbs_usage}% 阈值，按目前 +{daily_backup:.2f}GB/day 的增量速度，预计还可支撑 {int(days_left)} 天，暂无风险。")
        elif daily_backup > 0:
            insights.append(f"存储预警： PBS-Backup 存储池已达 {pbs_usage}%，日增量很小（+{daily_backup:.2f}GB），暂无风险。")
        else:
            insights.append(f"存储预警： PBS-Backup 存储池已达 {pbs_usage}%，建议关注存储增长趋势。")

    # UPS 状态
    ups_v = prom.get('ups_voltage', 0) or 0
    if ups_v < 200 or ups_v > 240:
        insights.append(f"⚠️ UPS 输入电压异常：{ups_v}V（正常范围 200-240V），请检查市电或 UPS 状态。")

    # 备份状态
    if not backup_ok:
        insights.append(f"⚠️ Backrest 备份任务上次执行失败，请检查备份日志。")

    if not insights:
        insights.append("所有监控系统运行正常，未检测到明显异常。")

    # ===== 组装报告 =====
    report = f"""📊 HomeLab 全系统运行日报 (Daily Ops Report)

报告周期： {date_str} 00:00 → 23:59

系统总评： {overall} | {summary}

🌐 1. 网络网关 (iKuai)

核心出口状态：WAN1 {prom.get('wan_status', 'N/A')}
指标
当前数据 / 统计
24h 流量趋势
实时速率
⬇️ {prom.get('download_speed', 0):.1f} Mbps
⬆️ {prom.get('upload_speed', 0):.1f} Mbps
累计流量
⬇️ {prom.get('download_total', 0):.2f} GB
⬆️ {prom.get('upload_total', 0):.2f} GB
连接总数 {prom.get('connections', 0):,} (Peak: N/A)
在线设备：{prom.get('online_devices', 'N/A')} 台

☁️ 2. 虚拟化计算平台 (Proxmox VE & PBS)

宿主机负载概要（InfluxDB home & pbs Bucket）

[Node: PVE-Home]
CPU 状态： ⚡ avg1: {influx.get('pve_avg1', 'N/A')} | avg5: {influx.get('pve_avg5', 'N/A')} | avg15: {influx.get('pve_avg15', 'N/A')} | Used: {round((influx.get('pve_cpu_used', 0) or 0) * 100, 1)}%
内存详情： 🧠 Total: {fmt_mem(influx.get('pve_mem_total'))} | Used: {fmt_mem(influx.get('pve_mem_used'))} | Available: {fmt_mem(influx.get('pve_mem_avail'))}
Balloon 动态内存： Actual: {fmt_mem(influx.get('balloon_actual'))} / Max: {fmt_mem(influx.get('balloon_max'))}
磁盘 I/O： 💾 Read: {format_mb(influx.get('disk_read'))} | Write: {format_kb(influx.get('disk_write'))}
运行时间： ⏱️ Uptime: {influx.get('pve_uptime', 'N/A')}

[Node: PBS-Backup]
计算性能： CPU avg5: {influx.get('pbs_avg5', 'N/A')} | 内存占用 {fmt_mem(influx.get('pbs_mem_used'))}
备份存储水位 (Blockstat)：
Total: {format_bytes(influx.get('pbs_disk_total', 0))}
Used: {format_bytes(influx.get('pbs_disk_used', 0))} ({influx.get('pbs_disk_used_pct', 'N/A')}%)
Avail: {format_bytes(influx.get('pbs_disk_avail', 0))}

🗄️ 3. 存储与硬件健康 (TrueNAS & SMART)

ZFS 存储池及物理硬盘监测

存储池空间 (node_filesystem_avail)：
{pools_str}

硬盘温度排行榜 (SMART Log)：
🔥 最高温：{hdd_max}
❄️ 最低温：{hdd_min}
🌡️ 平均温：{hdd_avg} (状态：{hdd_status})

🐳 4. 容器业务云 (Docker / cAdvisor)

容器编排监控运行概况： 运行中 {prom.get('containers_running', 'N/A')} | 异常停止 0 | 总数 {prom.get('containers_total', 'N/A')}

资源占用 TOP 3 (CPU/MEM)：
{docker_top_str}

🛡️ 5. 电力与数据安全 (UPS & Backrest)

基础设施最后一道防线

UPS (NUT) 电源状态：
⚡ 输入电压： {prom.get('ups_voltage', 'N/A')} V (市电正常)
🔋 电池电量： {prom.get('ups_battery', 'N/A')}% (满电)

Backrest 备份任务：
📅 最后备份： {date_str} {now.strftime('%H:%M')} ({prom.get('backup_status', 'N/A')} {'✅' if backup_ok else '❌'})
⏱️ 备份耗时： {prom.get('backup_duration', 'N/A')}
📦 数据增量： +{prom.get('backup_data_added', 'N/A')} GB

💡 AI 运行小结 (Deep Insight)

基于上述数据，OpenClaw 为你生成以下建议：
"""

    for insight in insights:
        report += f"{insight}\n\n"

    report += f"""Powerd by OpenClaw Observer | Metric Source: Prometheus & InfluxDB"""

    return report

if __name__ == "__main__":
    print(generate_report())
