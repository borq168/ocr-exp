"""
日志配置和管理
统一的日志系统，支持多种输出格式和级别
"""

import sys
from pathlib import Path
from typing import Any, Dict, Optional

from loguru import logger

from .config import settings


class LogManager:
    """日志管理器"""

    def __init__(self):
        self.configured = False
        self._loggers: Dict[str, Any] = {}

    def setup_logging(self, force_reload: bool = False):
        """配置日志系统"""
        if self.configured and not force_reload:
            return

        # 移除默认handler
        logger.remove()

        # 确保日志目录存在 - 支持Docker环境
        # 在Docker中，使用/tmp/logs确保有写权限
        if Path("/app/app").exists():
            # Docker环境 - 使用临时目录确保写权限
            log_dir = Path("/tmp/logs")
        else:
            # 本地开发环境
            log_dir = Path("logs")
            
        log_dir.mkdir(exist_ok=True, parents=True)

        # 控制台输出 - 开发环境彩色，生产环境简化
        if settings.debug:
            console_format = (
                "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                "<level>{level: <8}</level> | "
                "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
                "<level>{message}</level>"
            )
        else:
            console_format = (
                "{time:YYYY-MM-DD HH:mm:ss} | "
                "{level: <8} | "
                "{name}:{function}:{line} | "
                "{message}"
            )

        logger.add(
            sys.stdout,
            format=console_format,
            level="DEBUG" if settings.debug else "INFO",
            colorize=settings.debug,
            backtrace=settings.debug,
            diagnose=settings.debug,
        )

        # 应用日志文件
        logger.add(
            log_dir / "app.log",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
            level="INFO",
            rotation="100 MB",
            retention="30 days",
            compression="zip",
            encoding="utf-8",
        )

        # 错误日志文件
        logger.add(
            log_dir / "error.log",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}\n{exception}",
            level="ERROR",
            rotation="50 MB",
            retention="60 days",
            compression="zip",
            encoding="utf-8",
            backtrace=True,
            diagnose=True,
        )

        # 审计日志文件（重要操作记录）
        logger.add(
            log_dir / "audit.log",
            format="{time:YYYY-MM-DD HH:mm:ss} | {extra[user_id]:-} | {extra[action]:-} | {message}",
            level="INFO",
            rotation="50 MB",
            retention="1 year",
            compression="zip",
            encoding="utf-8",
            filter=lambda record: "audit" in record["extra"],
        )

        # 性能日志文件
        logger.add(
            log_dir / "performance.log",
            format="{time:YYYY-MM-DD HH:mm:ss} | {extra[duration]:-} | {extra[endpoint]:-} | {message}",
            level="INFO",
            rotation="100 MB",
            retention="14 days",
            compression="zip",
            encoding="utf-8",
            filter=lambda record: "performance" in record["extra"],
        )

        # 开发模式下的详细日志
        if settings.debug:
            logger.add(
                log_dir / "debug.log",
                format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} | {message}\n{exception}",
                level="DEBUG",
                rotation="50 MB",
                retention="7 days",
                compression="zip",
                encoding="utf-8",
                backtrace=True,
                diagnose=True,
            )

        self.configured = True
        logger.info("日志系统初始化完成")

    def get_logger(self, name: str):
        """获取特定名称的logger"""
        if name not in self._loggers:
            self._loggers[name] = logger.bind(name=name)
        return self._loggers[name]

    def audit_log(
        self, action: str, message: str, user_id: Optional[str] = None, **kwargs
    ):
        """记录审计日志"""
        logger.bind(
            audit=True, action=action, user_id=user_id or "system", **kwargs
        ).info(message)

    def performance_log(self, endpoint: str, duration: float, message: str, **kwargs):
        """记录性能日志"""
        logger.bind(
            performance=True, endpoint=endpoint, duration=f"{duration:.3f}ms", **kwargs
        ).info(message)


# 全局日志管理器实例
log_manager = LogManager()


# 便捷函数
def get_logger(name: str = "app"):
    """获取logger实例"""
    if not log_manager.configured:
        log_manager.setup_logging()
    return log_manager.get_logger(name)


def audit_log(action: str, message: str, user_id: Optional[str] = None, **kwargs):
    """记录审计日志"""
    log_manager.audit_log(action, message, user_id, **kwargs)


def performance_log(endpoint: str, duration: float, message: str, **kwargs):
    """记录性能日志"""
    log_manager.performance_log(endpoint, duration, message, **kwargs)
