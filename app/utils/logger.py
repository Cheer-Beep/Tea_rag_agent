# 本模块负责：统一日志输出，禁止使用 print() 调试

import logging
import sys


def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """获取命名的 logger 实例，输出到 stdout"""
    logger = logging.getLogger(name)
    logger.setLevel(level)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    if not logger.handlers:
        logger.addHandler(handler)
    return logger
