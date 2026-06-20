"""
Web 可视化监控面板
实时展示系统指标、容器状态、服务健康
"""
import os
import json
import urllib.request
from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

# 清理系统代理（干扰本地请求）
for key in ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"]:
    os.environ.pop(key, None)

MONITOR_URL = os.getenv("MONITOR_URL", "http://localhost:9090")

app = FastAPI(title="运维监控面板", version="2.0")

# 模板文件路径
TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates")
with open(os.path.join(TEMPLATE_DIR, "index.html"), encoding="utf-8") as f:
    INDEX_HTML = f.read()


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    """监控面板首页"""
    return INDEX_HTML


@app.get("/health")
def health():
    return {"status": "ok", "service": "dashboard"}


@app.get("/api/metrics")
def get_metrics():
    """从监控服务获取最新指标"""
    try:
        # 创建无代理的 opener
        proxy_handler = urllib.request.ProxyHandler({})
        opener = urllib.request.build_opener(proxy_handler)
        resp = opener.open(f"{MONITOR_URL}/api/status", timeout=5)
        return json.loads(resp.read())
    except Exception:
        return {
            "timestamp": datetime.now().isoformat(),
            "error": "监控服务不可达",
            "system": {},
            "container": {},
            "service": {"healthy": False},
        }
