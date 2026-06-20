"""
自动恢复 — 容器异常时自动重启
"""
import time
import logging
import docker
import os
import subprocess

logger = logging.getLogger("auto-healer")

CONTAINER_NAME = os.getenv("CONTAINER_NAME", "ai-service")
COOLDOWN_SECONDS = 30  # 冷却期, 防止无限重启


class AutoHealer:
    """自动恢复器"""

    def __init__(self):
        self.last_restart_time = 0
        self.restart_count = 0
        self.max_restarts_per_hour = 5

    def restart_container(self):
        """重启目标容器, 带冷却保护"""
        now = time.time()
        if now - self.last_restart_time < COOLDOWN_SECONDS:
            logger.warning("冷却期, 跳过重启")
            return False

        if self.restart_count >= self.max_restarts_per_hour:
            logger.critical(f"1小时内重启 {self.restart_count} 次, 已达上限, 需要人工介入!")
            return False

        try:
            client = docker.from_env()
            container = client.containers.get(CONTAINER_NAME)
            logger.info(f"🔄 重启容器 {CONTAINER_NAME} ...")
            container.restart()
            self.last_restart_time = now
            self.restart_count += 1
            logger.info(f"✅ 容器已重启 (本小时第 {self.restart_count} 次)")
            return True
        except docker.errors.NotFound:
            logger.error(f"容器 {CONTAINER_NAME} 不存在!")
        except Exception as e:
            logger.error(f"重启失败: {e}")

        return False

    def restart_docker_service(self):
        """重启整个 Docker 服务 (最后手段)"""
        try:
            logger.warning("尝试重启 Docker 服务...")
            subprocess.run(["service", "docker", "restart"], timeout=30)
            return True
        except Exception as e:
            logger.error(f"Docker 服务重启失败: {e}")
            return False
