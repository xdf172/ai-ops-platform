# AI 运维平台 v2.0

> **AI 模型部署 + 自动化运维监控 + 安全检测 一体化平台**

基于 FastAPI + Qwen2 + Docker + Nginx 构建，覆盖模型部署、反向代理、系统监控、自动恢复、安全分析的完整运维体系。

---

## 🏗 架构概览

```
                    ┌──────────────────────────────┐
                    │      Nginx (反向代理)          │
                    │   HTTP:80 + HTTPS + 限流       │
                    └──────┬────────────┬────────────┘
                           │            │
              ┌────────────▼──┐   ┌─────▼───────────┐
              │  AI 问答服务    │   │  可视化面板       │
              │  FastAPI       │   │  Chart.js 实时   │
              │  Qwen2-1.5B    │   │  监控仪表盘      │
              └───────┬────────┘   └─────────────────┘
                      │
              ┌───────▼──────────────────┐
              │   监控采集 + 自愈服务       │
              │   psutil + Docker API     │
              │   Prometheus /metrics     │
              └──────────────────────────┘
```

## 🚀 快速启动

```bash
# 1. 克隆项目
git clone <repo-url> && cd ai-ops-platform

# 2. 一键初始化
make init

# 3. 验证
make status
make test-api
```

浏览器访问：
- 监控面板：`http://localhost:8080`
- AI 健康检查：`http://localhost/health`

## 📁 项目结构

```
ai-ops-platform/
├── services/ai-service/   # AI 问答服务
│   ├── main.py            # FastAPI + Qwen2-1.5B
│   ├── config.py          # 环境变量配置
│   └── Dockerfile         # CUDA 基础镜像
├── proxy/                 # Nginx 反向代理
│   ├── nginx.conf         # 主配置
│   └── conf.d/            # 站点配置
├── monitor/               # 监控自愈模块
│   ├── app.py             # 主采集器 + /metrics
│   ├── collector.py       # 系统/容器指标
│   ├── health_checker.py  # 健康探测
│   └── auto_healer.py     # 自动恢复
├── dashboard/             # Web 可视化面板
│   ├── app.py             # 面板后端
│   └── templates/         # Chart.js 前端
├── scripts/               # 运维脚本
│   ├── daily_report.py    # 日报生成
│   ├── security_scan.sh   # 安全扫描
│   └── setup.sh           # 一键初始化
├── docker-compose.yml     # 统一编排
├── Makefile               # 快捷命令
└── .github/workflows/     # CI/CD
```

## 🛠 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| AI 模型 | Qwen2-1.5B + Transformers | GPU/CPU 自适应推理 |
| Web 框架 | FastAPI + Uvicorn | 异步高性能 |
| 反向代理 | Nginx | IP 白名单 + 限流 + HTTPS |
| 容器化 | Docker + Compose | 一键部署 |
| 监控 | psutil + Docker API | 系统+容器指标 |
| 可视化 | Chart.js | 实时曲线 |
| 可观测 | Prometheus /metrics | 标准指标端点 |
| 安全 | Nmap + tcpdump + 审计 | 安全扫描套件 |
| CI/CD | GitHub Actions | 自动构建 |

## 📋 常用命令

| 命令 | 说明 |
|------|------|
| `make init` | 一键初始化 |
| `make up` | 启动所有服务 |
| `make status` | 查看运行状态 |
| `make logs` | 查看全部日志 |
| `make report` | 生成运维日报 |
| `make scan` | 执行安全扫描 |
| `make test-api` | 测试 AI 接口 |
| `make clean` | 清理 |

## ✅ 验收标准

- [x] AI 服务 GPU 推理, 响应 < 5s
- [x] Nginx 反向代理 + 限流 + IP 白名单
- [x] 监控脚本 7×24 运行, 异常自动恢复
- [x] Web 面板实时展示, Prometheus 兼容
- [x] 每日自动生成运维日报
- [x] 一键安全扫描 + 报告输出
- [x] 容器崩溃自动重启
- [x] Docker Compose 统一编排
- [x] CI/CD 自动构建镜像

## 📄 License

MIT
