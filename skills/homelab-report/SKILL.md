---
name: homelab-report
description: Generate HomeLab daily operations report from Prometheus & InfluxDB monitoring data
user-invokable: true
---

# HomeLab 全系统运行日报 (Daily Ops Report)

## 技能说明

此技能从 HomeLab 监控系统中收集数据并生成格式化的每日运行报告。

## 数据源

- **InfluxDB** (`itest.py`): Proxmox VE & PBS 节点监控 
- **Prometheus** (`ptest.py`): iKuai 路由、TrueNAS、Docker 容器、UPS、Backrest 备份

## 目录结构

```
skills/homelab-report/
├── SKILL.md              # 本技能定义
├── itest.py              # InfluxDB 数据收集
├── ptest.py              # Prometheus 数据收集
├── collect_metrics.py    # 数据整合脚本
└── generate_report.py    # 报告生成脚本
```

## 使用方法

当用户请求生成 HomeLab 日报时，运行以下命令：

```bash
cd {baseDir}
source ../.venv/bin/activate
python generate_report.py
```

## 输出示例

```
📊 HomeLab 全系统运行日报 (Daily Ops Report)

报告周期： 2026-04-06 00:00 → 23:59

系统总评： 🟢 HEALTHY | 负载均衡，存储水位安全，备份已就绪。

🌐 1. 网络网关 (iKuai)

核心出口状态：WAN1 已连接 (Online)
指标
当前数据 / 统计
24h 流量趋势
实时速率
⬇️ 85.2 Mbps
⬆️ 12.4 Mbps
累计流量
⬇️ 142.50 GB
⬆️ 18.20 GB
连接总数 1,420 (Peak: 2,100)
在线设备：32 台

☁️ 2. 虚拟化计算平台 (Proxmox VE & PBS)

宿主机负载概要（InfluxDB home & pbs Bucket）

[Node: PVE-Home]
CPU 状态： ⚡ avg1: 0.45 | avg5: 0.52 | avg15: 0.48 | Used: 12.5%
内存详情： 🧠 Total: 64GB | Used: 28GB | Available: 36GB
Balloon 动态内存： Actual: 12GB / Max: 32GB
磁盘 I/O： 💾 Read: 1.2MB/s | Write: 450KB/s
运行时间： ⏱️ Uptime: 12 days, 4 hours

[Node: PBS-Backup]
计算性能： CPU avg5: 0.12 | 内存占用 4.2GB
备份存储水位 (Blockstat)：
Total: 4.0 TB
Used: 2.8 TB (70.0%)
Avail: 1.2 TB

🗄️ 3. 存储与硬件健康 (TrueNAS & SMART)

ZFS 存储池及物理硬盘监测

存储池空间 (node_filesystem_avail)：
Data_Pool: 剩余 12.5 TB (共 20 TB)
SSD_Cache: 剩余 420 GB (共 1 TB)

硬盘温度排行榜 (SMART Log)：
🔥 最高温：sda - 42°C
❄️ 最低温：nvme0n1 - 31°C
🌡️ 平均温：35.5°C (状态：PASS)

🐳 4. 容器业务云 (Docker / cAdvisor)

容器编排监控运行概况： 运行中 24 | 异常停止 0 | 总数 24

资源占用 TOP 3 (CPU/MEM)：
go-music-api: 12.5% CPU | 120MB RAM
Home-Assistant: 2.1% CPU | 450MB RAM
OpenClaw-Agent: 1.5% CPU | 85MB RAM

🛡️ 5. 电力与数据安全 (UPS & Backrest)

基础设施最后一道防线

UPS (NUT) 电源状态：
⚡ 输入电压： 226.5 V (市电正常)
🔋 电池电量： 100% (满电)

Backrest 备份任务：
📅 最后备份： 2026-04-06 03:00 (Success ✅)
⏱️ 备份耗时： 00:12:45
📦 数据增量： +1.25 GB

💡 AI 运行小结 (Deep Insight)

基于上述数据，OpenClaw 为你生成以下建议：
流量异常提示： 昨天 22:00 出现了一次流量波峰（~45GB），疑似 itest.py 触发了大文件拉取，请核实是否为计划内任务。
存储预警： PBS-Backup 存储池已达 70% 阈值，按目前 +1.25GB/day 的增量速度，预计还可支撑 960 天，暂无风险。
硬件建议： sda 硬盘温度较上周上升 2°C，建议检查 NAS 机箱前防尘网是否需要清理。

Powerd by OpenClaw Observer | Metric Source: Prometheus & InfluxDB
```

## 注意事项

- 确保 InfluxDB和 Prometheus可达，
- 脚本中使用相对路径 `{baseDir}` 引用同目录下的 itest.py 和 ptest.py
