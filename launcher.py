#!/usr/bin/env python3
"""
AI 运维平台 - 一键启动器 (Windows 原生版)
启动: python launcher.py
"""
import os
import sys
import time
import threading
import subprocess
import requests
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
sys.path.insert(0, BASE_DIR)

# 确保日志目录存在
os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, "reports"), exist_ok=True)

PROCESSES = []


def log(msg: str):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}")


def start_service(name: str, app_module: str, port: int, workdir: str = None):
    """启动一个 uvicorn 服务进程"""
    log(f"Starting {name} -> http://localhost:{port}")
    if workdir is None:
        workdir = BASE_DIR
    code = f"import uvicorn; uvicorn.run('{app_module}', host='0.0.0.0', port={port}, log_level='warning')"
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.Popen(
        [sys.executable, "-X", "utf8", "-c", code],
        cwd=workdir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=env,
    )
    PROCESSES.append((name, p))
    threading.Thread(target=stream_logs, args=(name, p), daemon=True).start()


def stream_logs(name: str, proc: subprocess.Popen):
    """读取子进程输出并写入日志"""
    logfile = os.path.join(BASE_DIR, "logs", f"{name.lower().replace(' ', '-')}.log")
    with open(logfile, "ab") as f:
        for line in proc.stdout:
            ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S").encode()
            f.write(ts + b" " + line)
            f.flush()


def print_banner():
    print("""
+==============================================+
|       AI Operations Platform v2.0             |
|                                              |
|   AI Service:   http://localhost:8000         |
|   Dashboard:    http://localhost:8080         |
|   Monitor API:  http://localhost:9090         |
|                                              |
|   Press Ctrl+C to stop all services          |
+==============================================+
""")


def main():
    print_banner()

    # 1. 启动 AI 服务 (GPU)
    start_service(
        "AI-Service", "main:app", 8000,
        workdir=os.path.join(BASE_DIR, "services", "ai-service"),
    )

    # 2. 启动监控采集器 → 独立端口
    start_service("监控采集器", "windows_monitor:app", 9090)

    # 3. 启动仪表盘
    start_service(
        "Dashboard", "app:app", 8080,
        workdir=os.path.join(BASE_DIR, "dashboard"),
    )

    # 等待一会儿让服务启动
    log("等待服务就绪...")
    time.sleep(5)

    # 健康检查
    for name, port in [("AI服务", 8000), ("仪表盘", 8080), ("监控", 9090)]:
        try:
            resp = urllib.request.urlopen(f"http://localhost:{port}/health", timeout=5)
            status = "[OK]" if resp.getcode() == 200 else "[FAIL]"
        except Exception:
            status = "[FAIL]"
        log(f"  {status} {name} (端口 {port})")

    log("")
    log("All services started. Press Ctrl+C to stop")
    log("")

    # 等待退出信号
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        shutdown()


def shutdown():
    log("\n正在停止所有服务...")
    for name, p in PROCESSES:
        if isinstance(p, subprocess.Popen):
            log(f"  停止 {name}...")
            p.terminate()
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
    log("全部已停止。")
    sys.exit(0)


if __name__ == "__main__":
    main()
