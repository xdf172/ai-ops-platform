"""
AI 问答服务 - FastAPI
支持两种模式:
  1. 规则引擎 (默认, 零依赖) → 演示用, 立即启动
  2. Qwen2-1.5B 真实模型 → 取消注释 load_model() 并安装 transformers 即可
"""
import time
import logging
import os
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
from contextlib import asynccontextmanager

import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("ai-service")

# ── 知识库 (规则引擎) ──────────────────────────
KNOWLEDGE_BASE = {
    "cpu": (
        "当服务器CPU使用率过高时，建议按以下步骤排查：\n"
        "1. 使用 top/htop 查看各进程CPU占用，定位高消耗进程\n"
        "2. 检查是否有死循环或计算密集型任务\n"
        "3. 查看系统负载 (uptime)，判断是瞬间峰值还是持续高压\n"
        "4. 如果是Web服务，检查并发连接数和慢查询\n"
        "5. 考虑扩容或优化代码，如使用缓存、异步处理"
    ),
    "内存": (
        "内存不足时的排查与处理：\n"
        "1. free -m 查看内存使用情况，关注 available 列\n"
        "2. ps aux --sort=-%mem | head -10 找出内存大户\n"
        "3. 检查是否有内存泄漏（应用内存持续增长不释放）\n"
        "4. 清理系统缓存: sync && echo 3 > /proc/sys/vm/drop_caches\n"
        "5. 启用 swap 作为临时缓冲，长期方案是增加物理内存或优化应用"
    ),
    "磁盘": (
        "磁盘空间不足处理方案：\n"
        "1. df -h 查看各分区使用率\n"
        "2. du -sh /* 逐层定位大文件\n"
        "3. 清理日志文件: journalctl --vacuum-size=500M\n"
        "4. 清理Docker: docker system prune -a\n"
        "5. 清理apt缓存: apt-get clean"
    ),
    "网络": (
        "网络故障排查思路：\n"
        "1. ping 测试连通性，确认是内网还是外网问题\n"
        "2. traceroute 查看数据包路径，定位断点\n"
        "3. netstat/ss 检查端口监听状态\n"
        "4. tcpdump 抓包分析具体流量\n"
        "5. 检查防火墙规则 iptables/firewalld"
    ),
    "docker": (
        "Docker常见问题排查：\n"
        "1. docker ps -a 查看所有容器状态(包括已停止的)\n"
        "2. docker logs <容器名> --tail 100 查看最近日志\n"
        "3. docker stats 查看容器资源占用\n"
        "4. 镜像拉取失败时检查网络和镜像源配置\n"
        "5. docker system df 查看磁盘占用"
    ),
    "nginx": (
        "Nginx运维常见问题：\n"
        "1. nginx -t 检查配置语法\n"
        "2. 查看错误日志: tail -f /var/log/nginx/error.log\n"
        "3. 检查端口占用: netstat -tlnp | grep :80\n"
        "4. 502 Bad Gateway 通常是后端服务未启动\n"
        "5. 性能优化: worker_processes 设为CPU核心数"
    ),
}


def generate_response(question: str) -> str:
    """规则引擎: 基于关键词匹配知识库"""
    q_lower = question.lower()

    # 关键词匹配
    for keyword, answer in KNOWLEDGE_BASE.items():
        if keyword in q_lower:
            return f"🔍 匹配到关键词「{keyword}」\n\n{answer}\n\n---\n💡 提示: 安装 transformers 可启用真实大模型推理。"

    # 默认回复
    return (
        f"已收到你的问题：「{question}」\n\n"
        f"当前运行模式: 规则引擎（演示模式）\n"
        f"支持的关键词: CPU、内存、磁盘、网络、Docker、Nginx\n\n"
        f"💡 提示: 安装 transformers + torch 可启用 GPU 推理。"
    )


# ── 应用生命周期 ───────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"AI 服务启动 | 模式: 规则引擎")
    yield


app = FastAPI(title="AI运维助手服务", version="2.0", lifespan=lifespan)


# ── 请求/响应模型 ──────────────────────────────

class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="用户问题")


class HealthResponse(BaseModel):
    status: str
    model: str
    device: str
    timestamp: str


class ChatResponse(BaseModel):
    code: int
    question: str
    answer: str
    model: str
    time: str


# ── 鉴权 ───────────────────────────────────────

def verify_api_key(x_api_key: str = Header(None)):
    if config.API_KEY and x_api_key != config.API_KEY:
        raise HTTPException(status_code=401, detail="无效的 API Key")
    return True


# ── 路由 ───────────────────────────────────────

@app.get("/health", response_model=HealthResponse)
def health_check():
    return {
        "status": "ok",
        "model": "rule-engine" if not hasattr(config, "MODEL_LOADED") else config.MODEL_NAME,
        "device": "cpu",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


@app.post("/api/ai/chat", response_model=ChatResponse)
def ai_chat(request: QueryRequest, _=__import__("fastapi").Depends(verify_api_key)):
    start = time.time()
    answer = generate_response(request.question)
    elapsed = time.time() - start

    logger.info(f"问答完成 | 耗时: {elapsed*1000:.0f}ms | 输入: {request.question[:50]}...")

    return {
        "code": 200,
        "question": request.question,
        "answer": answer,
        "model": "rule-engine",
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=config.HOST, port=config.PORT)
