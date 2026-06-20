# ==========================================
# AI 运维平台 - Makefile 快捷命令
# ==========================================

.PHONY: help up down build restart status logs clean report scan shell

help: ## 显示帮助信息
	@echo "AI 运维平台 v2.0 - 可用命令:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

up: ## 启动全部服务 (后台)
	docker compose up -d

down: ## 停止全部服务
	docker compose down

restart: ## 重启全部服务
	docker compose down && docker compose up -d

build: ## 重新构建所有镜像
	docker compose build --no-cache

status: ## 查看服务运行状态
	@docker compose ps
	@echo ""
	@echo "━━ 健康检查 ━━━━━━━━━━━━━━━━━━━━"
	@curl -sf http://localhost:8000/health 2>/dev/null && echo "" || echo "  AI 服务: ❌"
	@curl -sf http://localhost:9090/health 2>/dev/null && echo "" || echo "  监控服务: ❌"
	@curl -sf http://localhost:8080/health 2>/dev/null && echo "" || echo "  面板: ❌"
	@curl -sf http://localhost/health 2>/dev/null && echo "" || echo "  Nginx: ❌"

logs: ## 查看所有服务日志 (Ctrl+C 退出)
	docker compose logs -f --tail=100

logs-ai: ## 查看 AI 服务日志
	docker compose logs -f ai-service

logs-nginx: ## 查看 Nginx 日志
	docker compose logs -f nginx

logs-monitor: ## 查看监控日志
	docker compose logs -f monitor

report: ## 生成今日运维日报
	docker compose exec monitor python /app/../scripts/daily_report.py || \
	python3 scripts/daily_report.py

scan: ## 执行安全扫描
	docker compose exec monitor bash /app/../scripts/security_scan.sh || \
	bash scripts/security_scan.sh

shell-ai: ## 进入 AI 服务容器
	docker compose exec ai-service bash

shell-nginx: ## 进入 Nginx 容器
	docker compose exec nginx sh

test-api: ## 测试 AI 问答接口
	curl -X POST http://localhost/api/ai/chat \
		-H "Content-Type: application/json" \
		-d '{"question":"服务器CPU高怎么办"}'

test-health: ## 测试所有健康检查端点
	@echo "AI 服务:" && curl -s http://localhost/health | python3 -m json.tool 2>/dev/null || true
	@echo "" && echo "监控:" && curl -s http://localhost:9090/health | python3 -m json.tool 2>/dev/null || true
	@echo "" && echo "面板:" && curl -s http://localhost:8080/health | python3 -m json.tool 2>/dev/null || true

clean: ## 清理日志和构建缓存
	docker compose down -v
	rm -rf logs/*.log
	@echo "已清理"

init: ## 一键初始化 (首次使用)
	bash scripts/setup.sh
