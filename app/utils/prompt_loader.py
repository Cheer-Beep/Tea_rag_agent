# 本模块负责：从 app/prompts/ 目录加载提示词模板文件

from app.utils.paths import get_abs_path


def load_prompt(filename: str) -> str:
    """从 prompts 目录加载纯文本提示词"""
    path = get_abs_path(f"app/prompts/{filename}")
    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()


def load_system_prompt() -> str:
    return load_prompt("system_prompt.txt")
