from influxdb_client import InfluxDBClient
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
import os

load_dotenv()

# ============== 配置区 (按需修改) ==============
INFLUXDB_URL = os.getenv("INFLUXDB_URL")
INFLUXDB_TOKEN = os.getenv("INFLUXDB_TOKEN")
INFLUXDB_ORG = os.getenv("INFLUXDB_ORG")
# =============================================

# 时间范围: 最近24小时，每5分钟一个点
end_time = datetime.now(timezone.utc)
start_time = end_time - timedelta(hours=24)

# ============== Home Bucket 查询 ==============
home_queries = [
    # System - VM基本状态
    ('home_system_cpu', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "system" and r["_field"] == "cpu") |> window(every: 5m) |> last()'),
    ('home_system_mem', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "system" and r["_field"] == "mem") |> window(every: 5m) |> last()'),
    ('home_system_maxmem', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "system" and r["_field"] == "maxmem") |> window(every: 5m) |> last()'),
    ('home_system_diskread', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "system" and r["_field"] == "diskread") |> window(every: 5m) |> last()'),
    ('home_system_diskwrite', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "system" and r["_field"] == "diskwrite") |> window(every: 5m) |> last()'),
    ('home_system_netin', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "system" and r["_field"] == "netin") |> window(every: 5m) |> last()'),
    ('home_system_netout', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "system" and r["_field"] == "netout") |> window(every: 5m) |> last()'),
    ('home_system_uptime', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "system" and r["_field"] == "uptime") |> window(every: 5m) |> last()'),

    # Memory
    ('home_memory_memtotal', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "memory" and r["_field"] == "memtotal") |> window(every: 5m) |> last()'),
    ('home_memory_memused', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "memory" and r["_field"] == "memused") |> window(every: 5m) |> last()'),
    ('home_memory_memavailable', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "memory" and r["_field"] == "memavailable") |> window(every: 5m) |> last()'),

    # CPustat
    ('home_cpustat_avg1', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "cpustat" and r["_field"] == "avg1") |> window(every: 5m) |> last()'),
    ('home_cpustat_avg5', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "cpustat" and r["_field"] == "avg5") |> window(every: 5m) |> last()'),
    ('home_cpustat_avg15', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "cpustat" and r["_field"] == "avg15") |> window(every: 5m) |> last()'),
    ('home_cpustat_used', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "cpustat" and r["_field"] == "used") |> window(every: 5m) |> last()'),

    # Nics (网络)
    ('home_nics_netin', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "nics" and r["_field"] == "netin") |> window(every: 5m) |> last()'),
    ('home_nics_netout', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "nics" and r["_field"] == "netout") |> window(every: 5m) |> last()'),

    # Ballooninfo (内存balloon驱动)
    ('home_ballooninfo_actual', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "ballooninfo" and r["_field"] == "actual") |> window(every: 5m) |> last()'),
    ('home_ballooninfo_max_mem', f'from(bucket: "home") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "ballooninfo" and r["_field"] == "max_mem") |> window(every: 5m) |> last()'),
]

# ============== PBS Bucket 查询 ==============
pbs_queries = [
    # Memory
    ('pbs_memory_memtotal', f'from(bucket: "pbs") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "memory" and r["_field"] == "memtotal") |> window(every: 5m) |> last()'),
    ('pbs_memory_memused', f'from(bucket: "pbs") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "memory" and r["_field"] == "memused") |> window(every: 5m) |> last()'),
    ('pbs_memory_memavailable', f'from(bucket: "pbs") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "memory" and r["_field"] == "memavailable") |> window(every: 5m) |> last()'),

    # CPustat
    ('pbs_cpustat_avg1', f'from(bucket: "pbs") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "cpustat" and r["_field"] == "avg1") |> window(every: 5m) |> last()'),
    ('pbs_cpustat_avg5', f'from(bucket: "pbs") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "cpustat" and r["_field"] == "avg5") |> window(every: 5m) |> last()'),
    ('pbs_cpustat_avg15', f'from(bucket: "pbs") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "cpustat" and r["_field"] == "avg15") |> window(every: 5m) |> last()'),
    ('pbs_cpustat_used', f'from(bucket: "pbs") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "cpustat" and r["_field"] == "used") |> window(every: 5m) |> last()'),

    # Nics
    ('pbs_nics_netin', f'from(bucket: "pbs") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "nics" and r["_field"] == "netin") |> window(every: 5m) |> last()'),
    ('pbs_nics_netout', f'from(bucket: "pbs") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "nics" and r["_field"] == "netout") |> window(every: 5m) |> last()'),

    # Blockstat (存储)
    ('pbs_blockstat_used', f'from(bucket: "pbs") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "blockstat" and r["_field"] == "used") |> window(every: 5m) |> last()'),
    ('pbs_blockstat_avail', f'from(bucket: "pbs") |> range(start: {start_time.isoformat()}, stop: {end_time.isoformat()}) |> filter(fn: (r) => r["_measurement"] == "blockstat" and r["_field"] == "avail") |> window(every: 5m) |> last()'),
]

# 合并所有查询
queries = home_queries + pbs_queries

# ============== 执行查询 ==============
client = InfluxDBClient(url=INFLUXDB_URL, token=INFLUXDB_TOKEN, org=INFLUXDB_ORG)
all_data = {}

for name, query in queries:
    result = client.query_api().query(query)
    tables = []
    for table in result:
        records = []
        for record in table.records:
            records.append({
                'time': record.get_time().isoformat() if hasattr(record, 'get_time') else str(record.time),
                'value': record.get_value(),
                'host': record.values.get('host', ''),
                'nodename': record.values.get('nodename', ''),
                'vmid': record.values.get('vmid', ''),
            })
        tables.append(records)
    all_data[name] = tables

client.close()

# 输出原始数据
print(all_data)
