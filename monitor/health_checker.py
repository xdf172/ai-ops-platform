"""
健康探测 — AI 服务可用性检测
"""
import time
import logging
import requests

logger = logging.getLogger("health-checker")

AI_SERVICE_URL = "http://ai-service:8000/health"
TIMEOUT = 5  # 秒
MAX_RETRIES = 3


def check_service_health():
    """探测 AI 服务健康状态, 返回 (is_healthy, response_time_ms)"""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            start = time.time()
            resp = requests.get(AI_SERVICE_URL, timeout=TIMEOUT)
            elapsed = round((time.time() - start) * 1000, 1)

            if resp.status_code == 200:
                logger.info(f"✅ 服务正常 | 响应: {elapsed}ms")
                return True, elapsed
            else:
                logger.warning(f"⚠ 服务异常 HTTP {resp.status_code} | 尝试 {attempt}/{MAX_RETRIES}")

        except requests.exceptions.Timeout:
            logger.warning(f"⏱ 服务超时 | 尝试 {attempt}/{MAX_RETRIES}")
        except requests.exceptions.ConnectionError:
            logger.warning(f"🔌 服务不可达 | 尝试 {attempt}/{MAX_RETRIES}")
        except Exception as e:
            logger.error(f"❌ 探测异常: {e} | 尝试 {attempt}/{MAX_RETRIES}")

    logger.error(f"服务健康检查失败, 已重试 {MAX_RETRIES} 次")
    return False, -1
