# ---- 阶段1: 构建 ----
FROM nvidia/cuda:12.1-runtime-ubuntu22.04 AS builder

RUN apt update && apt install -y --no-install-recommends \
    python3.11 python3.11-venv python3-pip \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 安装依赖 (利用 Docker 层缓存)
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt \
    -i https://pypi.tuna.tsinghua.edu.cn/simple

# ---- 阶段2: 运行 ----
FROM nvidia/cuda:12.1-runtime-ubuntu22.04

RUN apt update && apt install -y --no-install-recommends \
    python3.11 curl \
    && rm -rf /var/lib/apt/lists/* \
    && update-alternatives --install /usr/bin/python python /usr/bin/python3.11 1 \
    && update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1

WORKDIR /app

# 从 builder 复制已安装的依赖
COPY --from=builder /usr/local/lib/python3.11/dist-packages /usr/local/lib/python3.11/dist-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# 复制应用代码
COPY . .

# 模型缓存目录 (挂载卷避免重复下载)
VOLUME ["/root/.cache/huggingface"]

EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
