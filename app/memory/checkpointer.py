# 本模块负责：SqliteSaver 初始化，持久化 LangGraph 对话状态到 SQLite

from langgraph.checkpoint.sqlite import SqliteSaver

from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)


def get_checkpointer() -> SqliteSaver:
    """初始化 SqliteSaver 并返回"""
    logger.info(f"初始化 SqliteSaver: {Config.CHECKPOINTER_DB_PATH}")
    return SqliteSaver.from_conn_string(Config.CHECKPOINTER_DB_PATH)
