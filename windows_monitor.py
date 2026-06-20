"""
Windows 原生监控服务 — 系统指标采集 + AI 服务健康探测 + 自动恢复
运行端口: 9090
"""
import os
import time
import json
import logging
import threading
import subprocess
from datetime import datetime
from collections import deque

import psutil
import requests
from fastapi import FastAPI, Response
from fastapi.responses import PlainTextResponse

# ── 配置 ──────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)

AI_SERVICE_URL = "http://localhost:8000/health"
MONITOR_INTERVAL = int(os.getenv("MONITOR_INTERVAL", "120"))
CPU_THRESHOLD = int(os.getenv("CPU_THRESHOLD", "85"))
MEM_THRESHOLD = int(os.getenv("MEM_THRESHOLD", "85"))
DISK_THRESHOLD = int(os.getenv("DISK_THRESHOLD", "90"))

# ── 日志 ──────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(
            os.path.join(LOG_DIR, f"monitor_{datetime.now().strftime('%Y%m%d')}.log"),
            encoding="utf-8",
        ),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("windows-monitor")

# ── 指标缓存 ──────────────────────────────────
MAX_HISTORY = 60
metrics_history = deque(maxlen=MAX_HISTORY)
latest = {
    "timestamp": "",
    "system": {},
    "service": {"healthy": False, "response_time_ms": 0},
}


# ── 核心采集函数 ──────────────────────────────

def get_system_metrics() -> dict:
    """采集 Windows 系统指标"""
    cpu = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("C:\\")
    net = psutil.net_io_counters()

    metrics = {
        "cpu_percent": cpu,
        "mem_total_gb": round(mem.total / 1024**3, 1),
        "mem_used_percent": mem.percent,
        "mem_available_gb": round(mem.available / 1024**3, 1),
        "disk_total_gb": round(disk.total / 1024**3, 1),
        "disk_used_percent": disk.percent,
        "disk_free_gb": round(disk.free / 1024**3, 1),
        "net_sent_mb": round(net.bytes_sent / 1024**2, 2),
        "net_recv_mb": round(net.bytes_recv / 1024**2, 2),
        "timestamp": datetime.now().isoformat(),
    }

    # 阈值告警
    if cpu > CPU_THRESHOLD:
        logger.warning(f"CPU告警: {cpu}% > {CPU_THRESHOLD}%")
    if mem.percent > MEM_THRESHOLD:
        logger.warning(f"内存告警: {mem.percent}% > {MEM_THRESHOLD}%")
    if disk.percent > DISK_THRESHOLD:
        logger.warning(f"磁盘告警: {disk.percent}% > {DISK_THRESHOLD}%")

    return metrics


def check_ai_health() -> tuple:
    """探测 AI 服务 → (healthy: bool, response_ms: float)"""
    try:
        start = time.time()
        resp = requests.get(AI_SERVICE_URL, timeout=5)
        elapsed = round((time.time() - start) * 1000, 1)
        if resp.status_code == 200:
            return True, elapsed
        else:
            logger.warning(f"AI服务异常 HTTP {resp.status_code}")
            return False, elapsed
    except requests.exceptions.ConnectionError:
        logger.warning("AI服务不可达 (连接被拒绝)")
        return False, -1
    except requests.exceptions.Timeout:
        logger.warning("AI服务超时")
        return False, -1
    except Exception as e:
        logger.error(f"探测异常: {e}")
        return False, -1


def attempt_restart_ai():
    """尝试重启 AI 服务进程（Windows 上通过查找并终止+重建进程）"""
    logger.info("尝试自动恢复 AI 服务...")
    try:
        # 查找占用 8000 端口的进程
        for proc in psutil.process_iter(["pid", "name", "connections"]):
            try:
                for conn in proc.info.get("connections", []):
                    if hasattr(conn, "laddr") and conn.laddr.port == 8000:
                        logger.info(f"终止占用8000端口的进程: {proc.info['name']} (PID {proc.info['pid']})")
                        proc.terminate()
                        time.sleep(2)
                        if proc.is_running():
                            proc.kill()
                        break
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        # 尝试在本目录重新启动 AI 服务
        ai_script = os.path.join(BASE_DIR, "services", "ai-service", "main.py")
        if os.path.exists(ai_script):
            logger.info("重新启动 AI 服务...")
            subprocess.Popen(
                ["python", "-m", "uvicorn", "services.ai-service.main:app", "--host", "0.0.0.0", "--port", "8000"],
                cwd=BASE_DIR,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            return True
    except Exception as e:
        logger.error(f"自动恢复失败: {e}")
    return False


# ── 监控主循环 ────────────────────────────────

class MonitorService:
    """监控服务 - 后台线程中运行"""

    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        self.running = True
        self.failure_count = 0
        self.max_failures = 3

    def run_cycle(self):
        """执行一轮采集"""
        global latest, metrics_history
        logger.info("=" * 40 + " 采集周期 " + "=" * 40)

        # 系统指标
        sys_metrics = get_system_metrics()
        logger.info(
            f"系统 | CPU:{sys_metrics['cpu_percent']}% "
            f"内存:{sys_metrics['mem_used_percent']}% "
            f"磁盘:{sys_metrics['disk_used_percent']}%"
        )

        # AI 健康
        is_healthy, rt = check_ai_health()
        if is_healthy:
            logger.info(f"AI服务 ✅ | 响应 {rt}ms")
            self.failure_count = 0
        else:
            self.failure_count += 1
            logger.error(f"AI服务 ❌ | 连续失败 {self.failure_count}/{self.max_failures}次")
            if self.failure_count >= self.max_failures:
                logger.warning("触发自动恢复...")
                if attempt_restart_ai():
                    self.failure_count = 0

        # 更新缓存
        latest = {
            "timestamp": datetime.now().isoformat(),
            "system": sys_metrics,
            "service": {"healthy": is_healthy, "response_time_ms": rt},
        }
        metrics_history.append(latest.copy())

        logger.info("=" * 40 + " 周期结束 " + "=" * 40)

    def run_forever(self):
        """后台持续运行"""
        logger.info("监控服务已启动")
        while self.running:
            try:
                self.run_cycle()
            except Exception as e:
                logger.exception(f"采集异常: {e}")
            time.sleep(MONITOR_INTERVAL)


# ── FastAPI 端点 ──────────────────────────────

app = FastAPI(title="Windows 监控服务", version="2.0")
monitor_svc = None


@app.on_event("startup")
def start_background_monitor():
    global monitor_svc
    monitor_svc = MonitorService(BASE_DIR)
    # 先跑一轮
    monitor_svc.run_cycle()
    # 后台线程
    t = threading.Thread(target=monitor_svc.run_forever, daemon=True)
    t.start()


@app.get("/health")
def health():
    return {"status": "ok", "service": "windows-monitor"}


@app.get("/api/status")
def status():
    return latest


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    """Prometheus 格式"""
    s = latest.get("system", {})
    svc = latest.get("service", {})
    lines = [
        "# HELP system_cpu_percent CPU %",
        "# TYPE system_cpu_percent gauge",
        f"system_cpu_percent {s.get('cpu_percent', 0)}",
        "# HELP system_memory_percent Memory %",
        "# TYPE system_memory_percent gauge",
        f"system_memory_percent {s.get('mem_used_percent', 0)}",
        "# HELP system_disk_percent Disk %",
        "# TYPE system_disk_percent gauge",
        f"system_disk_percent {s.get('disk_used_percent', 0)}",
        "# HELP ai_service_healthy 1=healthy",
        "# TYPE ai_service_healthy gauge",
        f"ai_service_healthy {1 if svc.get('healthy') else 0}",
        "# HELP ai_service_response_ms Response time",
        "# TYPE ai_service_response_ms gauge",
        f"ai_service_response_ms {svc.get('response_time_ms', 0)}",
    ]
    return "\n".join(lines) + "\n"
