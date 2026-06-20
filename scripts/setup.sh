#!/bin/bash
# ==========================================
# AI 运维平台 - 一键初始化脚本
# 用法: bash setup.sh
# ==========================================
set -euo pipefail

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  AI 运维平台 - 一键初始化${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# ---- 1. 环境检查 ----
echo -e "${YELLOW}[1/6] 检查运行环境...${NC}"

DOCKER_VER=$(docker --version 2>/dev/null || echo "")
if [ -z "$DOCKER_VER" ]; then
    echo -e "${RED}❌ Docker 未安装, 请先安装 Docker${NC}"
    echo "   Windows: Docker Desktop (https://docker.com)"
    echo "   Linux:   curl -fsSL https://get.docker.com | sh"
    exit 1
fi
echo "  ✅ $DOCKER_VER"

COMPOSE_VER=$(docker compose version 2>/dev/null || echo "")
if [ -z "$COMPOSE_VER" ]; then
    echo -e "${RED}❌ Docker Compose 不可用${NC}"
    exit 1
fi
echo "  ✅ $COMPOSE_VER"

# GPU 检查 (可选)
if nvidia-smi &>/dev/null; then
    echo "  ✅ NVIDIA GPU 可用"
else
    echo "  ⚠️  未检测到 GPU, AI 服务将以 CPU 模式运行"
fi

# ---- 2. 环境变量 ----
echo ""
echo -e "${YELLOW}[2/6] 配置环境变量...${NC}"
if [ ! -f .env ]; then
    cp .env.example .env
    echo "  ✅ 已从 .env.example 生成 .env, 请按需修改 API_KEY 等配置"
else
    echo "  ✅ .env 已存在, 跳过"
fi

# ---- 3. 创建必要目录 ----
echo ""
echo -e "${YELLOW}[3/6] 创建运行时目录...${NC}"
mkdir -p logs reports proxy/certs
echo "  ✅ logs/ reports/ proxy/certs/ 已就绪"

# ---- 4. 拉取/构建镜像 ----
echo ""
echo -e "${YELLOW}[4/6] 构建 Docker 镜像...${NC}"
docker compose build --parallel
echo "  ✅ 镜像构建完成"

# ---- 5. 启动服务 ----
echo ""
echo -e "${YELLOW}[5/6] 启动全部服务...${NC}"
docker compose up -d
echo "  ✅ 容器已启动"

# ---- 6. 验证服务 ----
echo ""
echo -e "${YELLOW}[6/6] 验证服务可用性...${NC}"
sleep 5

# 等待服务就绪
for i in $(seq 1 12); do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        break
    fi
    echo "  等待 AI 服务就绪... ($i/12)"
    sleep 5
done

echo ""
echo "  ┌──────────────────────────────────────┐"
echo "  │  🏥 健康检查                          │"
echo "  ├──────────────────────────────────────┤"

# 检查各服务
check_url() {
    local name=$1 url=$2
    local http_code
    http_code=$(curl -s -o /dev/null -w "%{http_code}" "$url" 2>/dev/null || echo "000")
    if [ "$http_code" = "200" ]; then
        printf "  │  %-26s ✅ (%s)\n" "$name" "$http_code"
    else
        printf "  │  %-26s ❌ (%s)\n" "$name" "$http_code"
    fi
}

check_url "AI 服务"        "http://localhost:8000/health"
check_url "监控服务"        "http://localhost:9090/health"
check_url "面板"            "http://localhost:8080/health"
check_url "Nginx 代理"      "http://localhost/health"

echo "  └──────────────────────────────────────┘"

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  🎉 初始化完成!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo "  访问地址:"
echo "    AI 服务健康检查:  http://localhost/health"
echo "    AI 问答接口:      http://localhost/api/ai/chat"
echo "    监控面板:          http://localhost:8080"
echo "    监控指标:          http://localhost:9090/metrics"
echo ""
echo "  常用命令:"
echo "    docker compose ps      查看服务状态"
echo "    docker compose logs -f  查看日志"
echo "    make report            生成运维日报"
echo "    make scan              执行安全扫描"
echo ""
