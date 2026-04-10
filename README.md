Grafana 模板: https://grafana.com/grafana/dashboards/25143-home-lab-infrastructure57/

# HomeLab Report

从 Prometheus 和 InfluxDB 收集 HomeLab 监控数据，生成每日运行报告。

## 目录结构

```
homelab-report/
├── .env                    # 敏感配置（IP、Token 等）
├── itest.py                # InfluxDB 数据采集
├── ptest.py                # Prometheus 数据采集
├── collect_metrics.py     # 数据整合
└── generate_report.py      # 报告生成
```

## 依赖

```bash
pip install python-dotenv requests influxdb-client
```

## 配置

复制 `.env.example` 为 `.env` 并填入实际值：

```bash
cp .env.example .env
```

或手动创建 `.env`：

```env
# Prometheus
PROMETHEUS_URL=http://192.168.123.128:9090

# InfluxDB
INFLUXDB_URL=http://192.168.123.128:8086/
INFLUXDB_TOKEN=your_token_here
INFLUXDB_ORG=proxmox
```

## 数据源

| 脚本 | 数据源 | 监控内容 |
|------|--------|----------|
| `ptest.py` | Prometheus | iKuai 路由、TrueNAS、Docker、UPS、Backrest |
| `itest.py` | InfluxDB | Proxmox VE 和 PBS 节点指标 |

## 使用方法

```bash
cd skills/homelab-report
source ../../.venv/bin/activate  # 激活虚拟环境
python generate_report.py         # 生成完整报告
```

单独测试数据采集：

```bash
python ptest.py   # 测试 Prometheus 连接
python itest.py   # 测试 InfluxDB 连接
```