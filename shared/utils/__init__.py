"""
Shared utility functions.
"""

import logging
from functools import wraps
from typing import Callable, TypeVar

T = TypeVar("T")


def get_logger(name: str) -> logging.Logger:
    """获取配置好的logger"""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
        )
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


def log_decision(func: Callable[..., T]) -> Callable[..., T]:
    """装饰器：记录智能体决策日志"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        logger.info(f"Decision start: {func.__name__}")
        try:
            result = await func(*args, **kwargs)
            logger.info(f"Decision complete: {func.__name__}")
            return result
        except Exception as e:
            logger.error(f"Decision failed: {func.__name__} - {e}")
            raise
    return wrapper
