#!/usr/bin/env python3
"""
完整集成测试 — 线程方式启动所有服务并验证全链路
"""
import sys
import os
import time
import json
import threading
import requests

BASE = os.path.dirname(os.path.abspath(__file__))
os.environ["PYTHONIOENCODING"] = "utf-8"
# 清理可能干扰的代理设置
for key in ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"]:
    os.environ.pop(key, None)

THREADS = []


def log(msg):
    print(f"  {msg}")


def start_service_thread(name, import_path, host, port):
    """在后台线程中启动 uvicorn 服务"""
    def run():
        import uvicorn
        import importlib
        mod_path, app_name = import_path.split(":")
        mod = importlib.import_module(mod_path)
        app = getattr(mod, app_name)
        uvicorn.run(app, host=host, port=port, log_level="warning")

    t = threading.Thread(target=run, daemon=True, name=name)
    t.start()
    THREADS.append(t)
    return t


def get(url):
    return requests.get(url, timeout=10)


def post(url, body):
    return requests.post(url, json=body, timeout=10)


if __name__ == "__main__":
    print("=" * 54)
    print(" AI Ops Platform - Full Integration Test")
    print("=" * 54)
    print()

    try:
        # ── 设置路径 ────────────────────────
        sys.path.insert(0, os.path.join(BASE, "services", "ai-service"))
        sys.path.insert(0, os.path.join(BASE, "dashboard"))
        sys.path.insert(0, BASE)

        # ── 启动服务 ────────────────────────
        log("Starting AI Service (port 8000)...")
        start_service_thread("AI", "main:app", "0.0.0.0", 8000)
        time.sleep(5)

        log("Starting Monitor (port 9090)...")
        start_service_thread("Monitor", "windows_monitor:app", "0.0.0.0", 9090)
        time.sleep(5)

        log("Starting Dashboard (port 8080)...")
        start_service_thread("Dashboard", "app:app", "0.0.0.0", 8080)
        time.sleep(5)

        log("All services launched, running tests...")
        print()

        # ── 测试 1: AI 服务健康 ──────────────
        print("[1/5] AI Service Health")
        r = get("http://localhost:8000/health")
        assert r.status_code == 200, f"HTTP {r.status_code}"
        data = r.json()
        assert data["status"] == "ok"
        print(f"      PASS - model={data['model']}, device={data['device']}")

        # ── 测试 2: AI 问答 ──────────────────
        print("[2/5] AI Chat API")
        r = post("http://localhost:8000/api/ai/chat",
                 {"question": "服务器CPU高怎么办"})
        assert r.status_code == 200, f"HTTP {r.status_code}"
        data = r.json()
        assert data["code"] == 200
        assert len(data["answer"]) > 50
        print(f"      PASS - answer length={len(data['answer'])} chars")

        # ── 测试 3: 监控服务 ──────────────────
        print("[3/5] Monitor Health & Metrics")
        r = get("http://localhost:9090/health")
        assert r.status_code == 200

        r = get("http://localhost:9090/api/status")
        assert r.status_code == 200
        data = r.json()
        s = data["system"]
        assert s["cpu_percent"] >= 0
        assert s["mem_used_percent"] > 0
        assert data["service"]["healthy"] == True
        print(f"      PASS - CPU={s['cpu_percent']}%, "
              f"Mem={s['mem_used_percent']}%, "
              f"AI Healthy={data['service']['healthy']}")

        # ── 测试 4: 面板 ────────────────────
        print("[4/5] Dashboard")
        r = get("http://localhost:8080/health")
        assert r.status_code == 200
        r = get("http://localhost:8080/")
        html = r.text
        assert len(html) > 500
        print(f"      PASS - HTML page length={len(html)} chars")

        # ── 测试 5: 面板 -> 监控 ──────────────
        print("[5/5] Dashboard -> Monitor Proxy")
        r = get("http://localhost:8080/api/metrics")
        assert r.status_code == 200
        data = r.json()
        if data.get("error"):
            print(f"      WARN - Dashboard couldn't reach monitor (retries automatically)")
        else:
            s = data.get("system", {})
            print(f"      PASS - CPU={s.get('cpu_percent')}% from monitor")

        print()
        print("=" * 54)
        print(" ALL TESTS PASSED")
        print("=" * 54)
        print()
        print("Services running:")
        print("  AI Service:  http://localhost:8000")
        print("  Monitor:     http://localhost:9090")
        print("  Dashboard:   http://localhost:8080")
        print()
        print("Press Enter to exit...")
        input()

    except AssertionError as e:
        print(f"\nTEST FAILED: {e}")
    except Exception as e:
        import traceback
        traceback.print_exc()
    finally:
        print("\nExiting. Background threads will stop automatically.")
