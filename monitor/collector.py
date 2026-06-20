"""
指标采集器 — 系统指标 + 容器状态
提供 /metrics 端点兼容 Prometheus
"""
import time
import logging
import psutil
import docker
import os
from datetime import datetime

logger = logging.getLogger("collector")

# 告警阈值
CPU_THRESHOLD = int(os.getenv("CPU_THRESHOLD", "85"))
MEM_THRESHOLD = int(os.getenv("MEM_THRESHOLD", "85"))
DISK_THRESHOLD = int(os.getenv("DISK_THRESHOLD", "90"))

CONTAINER_NAME = os.getenv("CONTAINER_NAME", "ai-service")


def get_system_metrics():
    """采集系统运行指标"""
    cpu = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    net_io = psutil.net_io_counters()

    metrics = {
        "timestamp": datetime.now().isoformat(),
        "cpu_percent": cpu,
        "mem_total_gb": round(mem.total / 1024**3, 1),
        "mem_used_percent": mem.percent,
        "mem_available_gb": round(mem.available / 1024**3, 1),
        "disk_total_gb": round(disk.total / 1024**3, 1),
        "disk_used_percent": disk.percent,
        "disk_free_gb": round(disk.free / 1024**3, 1),
        "net_sent_mb": round(net_io.bytes_sent / 1024**2, 2),
        "net_recv_mb": round(net_io.bytes_recv / 1024**2, 2),
    }

    # 阈值告警
    if cpu > CPU_THRESHOLD:
        logger.warning(f"⚠ CPU告警: {cpu}% > {CPU_THRESHOLD}%")
    if mem.percent > MEM_THRESHOLD:
        logger.warning(f"⚠ 内存告警: {mem.percent}% > {MEM_THRESHOLD}%")
    if disk.percent > DISK_THRESHOLD:
        logger.warning(f"⚠ 磁盘告警: {disk.percent}% > {DISK_THRESHOLD}%")

    return metrics


def get_container_metrics():
    """采集 Docker 容器运行指标"""
    try:
        client = docker.from_env()
        container = client.containers.get(CONTAINER_NAME)
        status = container.status
        stats = container.stats(stream=False)

        cpu_delta = (
            stats["cpu_stats"]["cpu_usage"]["total_usage"]
            - stats["precpu_stats"]["cpu_usage"]["total_usage"]
        )
        system_delta = (
            stats["cpu_stats"]["system_cpu_usage"]
            - stats["precpu_stats"]["system_cpu_usage"]
        )
        num_cpus = stats["cpu_stats"].get("online_cpus", 1)
        container_cpu = round((cpu_delta / system_delta) * num_cpus * 100, 2) if system_delta > 0 else 0
        container_mem_mb = round(stats["memory_stats"]["usage"] / 1024**2, 2)

        return {
            "name": CONTAINER_NAME,
            "status": status,
            "cpu_percent": container_cpu,
            "mem_mb": container_mem_mb,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"容器指标采集失败: {e}")
        return {
            "name": CONTAINER_NAME,
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
        }


def generate_prometheus_metrics():
    """生成 Prometheus 格式的 /metrics 输出"""
    sys_metrics = get_system_metrics()
    container_metrics = get_container_metrics()

    lines = [
        "# HELP system_cpu_usage_percent Current CPU usage percentage",
        "# TYPE system_cpu_usage_percent gauge",
        f"system_cpu_usage_percent {sys_metrics['cpu_percent']}",
        "",
        "# HELP system_memory_used_percent Current memory usage percentage",
        "# TYPE system_memory_used_percent gauge",
        f"system_memory_used_percent {sys_metrics['mem_used_percent']}",
        "",
        "# HELP system_memory_total_gb Total memory in GB",
        "# TYPE system_memory_total_gb gauge",
        f"system_memory_total_gb {sys_metrics['mem_total_gb']}",
        "",
        "# HELP system_disk_used_percent Current disk usage percentage",
        "# TYPE system_disk_used_percent gauge",
        f"system_disk_used_percent {sys_metrics['disk_used_percent']}",
        "",
        "# HELP container_status Container running status (1=running, 0=other)",
        "# TYPE container_status gauge",
        f"container_status{{name=\"{container_metrics['name']}\"}} {1 if container_metrics['status'] == 'running' else 0}",
        "",
        "# HELP container_cpu_percent Container CPU usage %",
        "# TYPE container_cpu_percent gauge",
        f"container_cpu_percent{{name=\"{container_metrics['name']}\"}} {container_metrics.get('cpu_percent', 0)}",
        "",
        "# HELP container_mem_mb Container memory usage in MB",
        "# TYPE container_mem_mb gauge",
        f"container_mem_mb{{name=\"{container_metrics['name']}\"}} {container_metrics.get('mem_mb', 0)}",
    ]
    return "\n".join(lines) + "\n"
