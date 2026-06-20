"""
监控主程序 — 定时采集 + 健康探测 + 自动恢复
提供 /metrics 端点
"""
import os
import time
import logging
import threading
from datetime import datetime
from fastapi import FastAPI, Response
from fastapi.responses import PlainTextResponse

from collector import get_system_metrics, get_container_metrics, generate_prometheus_metrics
from health_checker import check_service_health
from auto_healer import AutoHealer

# 配置
LOG_DIR = os.getenv("LOG_DIR", "./logs")
MONITOR_INTERVAL = int(os.getenv("MONITOR_INTERVAL", "120"))

os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(
            f"{LOG_DIR}/monitor_{datetime.now().strftime('%Y%m%d')}.log",
            encoding="utf-8",
        ),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("monitor")

app = FastAPI(title="运维监控服务", version="2.0")
healer = AutoHealer()

# 最新指标缓存
latest_metrics = {}


def run_monitor_cycle():
    """执行一轮完整监控"""
    logger.info("=" * 40 + " 新一轮监控 " + "=" * 40)

    # 1. 系统指标
    sys_metrics = get_system_metrics()
    logger.info(
        f"系统: CPU {sys_metrics['cpu_percent']}% | "
        f"内存 {sys_metrics['mem_used_percent']}% | "
        f"磁盘 {sys_metrics['disk_used_percent']}% | "
        f"网络 RX {sys_metrics['net_recv_mb']}MB TX {sys_metrics['net_sent_mb']}MB"
    )

    # 2. 容器指标
    container_metrics = get_container_metrics()
    logger.info(f"容器: {container_metrics.get('status', 'unknown')}")

    # 3. 健康探测
    is_healthy, response_time = check_service_health()
    if not is_healthy:
        logger.error("服务不健康, 触发自动恢复...")
        healer.restart_container()

    # 4. 更新缓存
    global latest_metrics
    latest_metrics = {
        "timestamp": datetime.now().isoformat(),
        "system": sys_metrics,
        "container": container_metrics,
        "service": {
            "healthy": is_healthy,
            "response_time_ms": response_time,
        },
    }

    logger.info("=" * 40 + " 本轮监控结束 " + "=" * 40)


def monitor_loop():
    """后台监控循环"""
    while True:
        try:
            run_monitor_cycle()
        except Exception as e:
            logger.exception(f"监控周期异常: {e}")
        time.sleep(MONITOR_INTERVAL)


@app.on_event("startup")
def start_background_monitor():
    """启动后台监控线程"""
    thread = threading.Thread(target=monitor_loop, daemon=True)
    thread.start()
    logger.info("后台监控线程已启动")


@app.get("/health")
def health():
    return {"status": "ok", "service": "monitor"}


@app.get("/api/status")
def get_status():
    """返回最新监控状态"""
    return latest_metrics


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    """Prometheus 格式指标端点"""
    return generate_prometheus_metrics()


if __name__ == "__main__":
    import uvicorn
    # 先跑一轮
    run_monitor_cycle()
    # 启动 HTTP 服务
    uvicorn.run(app, host="0.0.0.0", port=9090)
