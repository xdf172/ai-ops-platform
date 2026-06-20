#!/usr/bin/env python3
"""
每日运维日报生成器
解析当天监控日志 → 汇总告警/可用率/资源 → 输出结构化日报
用法: python3 daily_report.py [--date YYYYMMDD]
"""
import os
import re
import sys
from datetime import datetime, timedelta
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(BASE_DIR, "logs")
REPORT_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(REPORT_DIR, exist_ok=True)


def parse_logs(date_str: str) -> dict:
    """解析指定日期的监控日志"""
    log_file = os.path.join(LOG_DIR, f"monitor_{date_str}.log")
    if not os.path.exists(log_file):
        return {"error": f"日志文件不存在: {log_file}"}

    with open(log_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    stats = {
        "total_cycles": 0,
        "warnings": [],
        "errors": [],
        "cpu_samples": [],
        "mem_samples": [],
        "disk_samples": [],
        "service_ok": 0,
        "service_fail": 0,
        "restart_events": [],
        "response_times_ms": [],
    }

    for line in lines:
        if "新一轮监控" in line:
            stats["total_cycles"] += 1

        if "WARNING" in line:
            stats["warnings"].append(line.strip()[26:])  # 去掉日期前缀

        if "ERROR" in line:
            stats["errors"].append(line.strip()[26:])

        cpu_match = re.search(r"CPU ([\d.]+)%", line)
        if cpu_match:
            stats["cpu_samples"].append(float(cpu_match.group(1)))

        mem_match = re.search(r"内存 ([\d.]+)%", line)
        if mem_match:
            stats["mem_samples"].append(float(mem_match.group(1)))

        disk_match = re.search(r"磁盘 ([\d.]+)%", line)
        if disk_match:
            stats["disk_samples"].append(float(disk_match.group(1)))

        if "服务正常" in line:
            stats["service_ok"] += 1

        if "服务异常" in line or "服务不可达" in line or "服务不健康" in line:
            stats["service_fail"] += 1

        if "重启" in line and ("已自动" in line or "已触发" in line or "重启容器" in line):
            stats["restart_events"].append(line.strip()[26:])

        rt_match = re.search(r"响应:\s*([\d.]+)ms", line)
        if rt_match:
            stats["response_times_ms"].append(float(rt_match.group(1)))

    return stats


def generate_report(stats: dict, date_str: str) -> str:
    """生成日报 Markdown"""
    date_display = f"{date_str[:4]}年{date_str[4:6]}月{date_str[6:8]}日"
    next_date = (datetime.strptime(date_str, "%Y%m%d") + timedelta(days=1)).strftime("%Y年%m月%d日")

    if "error" in stats:
        return f"# 运维日报 - {date_display}\n\n❌ {stats['error']}\n"

    total = stats["total_cycles"]
    total_probes = stats["service_ok"] + stats["service_fail"]
    availability = round(stats["service_ok"] / total_probes * 100, 2) if total_probes > 0 else 0
    avg_cpu = round(sum(stats["cpu_samples"]) / len(stats["cpu_samples"]), 1) if stats["cpu_samples"] else 0
    max_cpu = max(stats["cpu_samples"]) if stats["cpu_samples"] else 0
    avg_mem = round(sum(stats["mem_samples"]) / len(stats["mem_samples"]), 1) if stats["mem_samples"] else 0
    max_mem = max(stats["mem_samples"]) if stats["mem_samples"] else 0
    avg_rt = round(sum(stats["response_times_ms"]) / len(stats["response_times_ms"]), 1) if stats["response_times_ms"] else 0

    cpu_status = "✅ 正常" if max_cpu <= 85 else ("⚠️ 偏高" if max_cpu <= 95 else "🔴 告警")
    mem_status = "✅ 正常" if max_mem <= 85 else ("⚠️ 偏高" if max_mem <= 95 else "🔴 告警")
    svc_status = "✅ 达标" if availability >= 99.9 else ("⚠️ 偏低" if availability >= 95 else "🔴 异常")

    report = f"""# 运维日报

**日期**: {date_display}
**报告生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**下次报告时间**: {next_date} 00:05

---

## 一、监控概览

| 指标 | 数值 | 状态 |
|------|------|------|
| 监控总轮次 | {total} 次 | — |
| 服务健康检查 | {total_probes} 次 | — |
| **服务可用率** | **{availability}%** | {svc_status} |
| 告警次数 (WARNING) | {len(stats['warnings'])} 次 | {'🔴' if len(stats['warnings']) > 0 else '✅'} |
| 错误次数 (ERROR) | {len(stats['errors'])} 次 | {'🔴' if len(stats['errors']) > 0 else '✅'} |
| 自动重启事件 | {len(stats['restart_events'])} 次 | {'⚠️' if len(stats['restart_events']) > 0 else '✅'} |

## 二、系统资源统计

| 指标 | 平均值 | 峰值 | 状态 |
|------|--------|------|------|
| CPU 使用率 | {avg_cpu}% | {max_cpu}% | {cpu_status} |
| 内存使用率 | {avg_mem}% | {max_mem}% | {mem_status} |
| 平均响应时间 | {avg_rt}ms | — | — |

## 三、告警详情

"""
    if stats["warnings"]:
        for w in stats["warnings"][-10:]:  # 最近10条
            report += f"- ⚠️ {w}\n"
    else:
        report += "✅ 今日无告警记录\n"

    report += "\n## 四、异常 / 错误详情\n\n"
    if stats["errors"]:
        for e in stats["errors"][-10:]:
            report += f"- ❌ {e}\n"
    else:
        report += "✅ 今日无错误记录\n"

    report += "\n## 五、自动恢复记录\n\n"
    if stats["restart_events"]:
        for r in stats["restart_events"]:
            report += f"- 🔄 {r}\n"
    else:
        report += "✅ 今日无自动重启事件\n"

    report += f"""
## 六、运维建议

1. **CPU**: 峰值 {max_cpu}%, {'建议排查高CPU进程' if max_cpu > 85 else '运行平稳'}
2. **内存**: 峰值 {max_mem}%, {'建议检查内存泄漏或扩容' if max_mem > 85 else '运行平稳'}
3. **可用率**: {availability}%, {'建议排查异常原因' if availability < 99.9 else '服务稳定'}
4. **{'存在 ' + str(len(stats['errors'])) + ' 个错误，建议逐条排查' if stats['errors'] else '无待处理错误'}

---

*报告由 AI 运维平台自动生成 | v2.0*
"""
    return report


if __name__ == "__main__":
    # 支持 --date 参数指定日期
    target_date = datetime.now().strftime("%Y%m%d")
    for arg in sys.argv[1:]:
        if arg.startswith("--date="):
            target_date = arg.split("=")[1]
        elif arg == "--date" and len(sys.argv) > 2:
            target_date = sys.argv[sys.argv.index("--date") + 1]

    print(f"解析日志: {target_date}")
    stats = parse_logs(target_date)
    report = generate_report(stats, target_date)

    # 输出到控制台
    print(report)

    # 保存到文件
    report_path = os.path.join(REPORT_DIR, f"report_{target_date}.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"\n📄 日报已保存至: {report_path}")
