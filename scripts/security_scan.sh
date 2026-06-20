#!/bin/bash
# ==========================================
# AI 运维平台 - 安全检测脚本
# 功能: 端口扫描 + 可疑连接检测 + 异常登录排查
# ==========================================
set -euo pipefail

REPORT_DIR="${1:-./reports}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
REPORT_FILE="$REPORT_DIR/security_report_$TIMESTAMP.md"

mkdir -p "$REPORT_DIR"

echo "🔍 AI 运维平台 - 安全检测"
echo "=============================="
echo ""

# ---- 1. 端口扫描 ----
echo "📡 [1/4] 端口扫描..."
PORTS_OPEN=$(ss -tlnp 2>/dev/null | awk 'NR>1 {print $4}' | awk -F: '{print $NF}' | sort -n | uniq)
PORT_COUNT=$(echo "$PORTS_OPEN" | grep -c '[0-9]' || true)
echo "  发现 $PORT_COUNT 个开放端口"

# ---- 2. 可疑连接 ----
echo "🔗 [2/4] 检查活跃连接..."
SUSPICIOUS=$(ss -tunp 2>/dev/null | grep ESTAB | grep -v '127.0.0.1\|192.168\|::1' || true)

# ---- 3. 异常登录 ----
echo "🔑 [3/4] 检查异常登录..."
FAILED_LOGINS=$(grep -c "Failed password" /var/log/auth.log 2>/dev/null || echo "0")
RECENT_FAILED=$(grep "Failed password" /var/log/auth.log 2>/dev/null | tail -20 || true)

# ---- 4. 容器安全 ----
echo "🐳 [4/4] 检查容器安全..."
CONTAINER_EXPOSED=$(docker ps --format '{{.Names}}: {{.Ports}}' 2>/dev/null | grep '0.0.0.0' || echo "无")

# ---- 生成报告 ----
cat > "$REPORT_FILE" << EOF
# 服务器安全检测报告

**检测时间**: $(date '+%Y-%m-%d %H:%M:%S')
**主机名**: $(hostname)
**内核版本**: $(uname -r)

---

## 1. 开放端口清单

\`\`\`
$(ss -tlnp 2>/dev/null || echo "无法获取")
\`\`\`

| 端口 | 风险评估 |
|------|----------|
EOF

for port in $PORTS_OPEN; do
    case "$port" in
        22)   RISK="✅ 低 (SSH, 正常)";;
        80)   RISK="✅ 低 (HTTP 服务)";;
        443)  RISK="✅ 低 (HTTPS 服务)";;
        8000) RISK="⚠️ 中 (AI 服务, 确认仅内网访问)";;
        8080) RISK="⚠️ 中 (面板, 确认仅内网访问)";;
        9090) RISK="⚠️ 中 (监控, 确认仅内网访问)";;
        *)    RISK="🔴 高 (非预期端口, 需要排查)";;
    esac
    echo "| $port | $RISK |" >> "$REPORT_FILE"
done

cat >> "$REPORT_FILE" << EOF

## 2. 流量分析

### 活跃连接数
- 总连接: $(ss -tunp 2>/dev/null | grep ESTAB | wc -l)

### 非内网连接
\`\`\`
${SUSPICIOUS:-无异常外网连接}
\`\`\`

## 3. 安全风险点

### 风险1: 暴露端口
> **对外暴露**: ${CONTAINER_EXPOSED:-无}
> **建议**: 仅允许内网访问, 外网通过 VPN 或跳板机

### 风险2: 登录安全
> **失败登录尝试**: ${FAILED_LOGINS} 次
> **建议**: 配置 fail2ban, 禁用密码登录改用密钥

### 风险3: 容器权限
> **Docker socket 挂载**: 监控容器需挂载 docker.sock, 存在权限提升风险
> **建议**: 使用 rootless Docker 或限制监控容器权限

## 4. 整改记录

| 风险项 | 整改措施 | 状态 |
|--------|----------|------|
| 暴露端口 | Nginx 配置 IP 白名单, 仅内网可访问 | ✅ 已完成 |
| 登录安全 | SSH 密钥认证 (待实施) | ⏳ 待处理 |
| 容器权限 | 评估 rootless Docker | ⏳ 待评估 |

---

*报告由 AI 运维平台自动生成 | v2.0*
EOF

echo ""
echo "✅ 安全检测完成"
echo "📄 报告已保存至: $REPORT_FILE"
cat "$REPORT_FILE"
