# 本模块负责：提供项目根目录定位和绝对路径转换能力

import os

# 本文件位于 app/utils/，向上两级即为项目根目录
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))


def get_abs_path(relative_path: str) -> str:
    """返回相对于项目根目录的绝对路径"""
    return os.path.join(PROJECT_ROOT, relative_path)
