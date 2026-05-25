# 本模块负责：SqliteSaver 初始化，持久化 LangGraph 对话状态到 SQLite

from langgraph.checkpoint.sqlite import SqliteSaver

from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)

# 保持 context manager 引用，防止 GC 回收导致 SQLite 连接关闭
_cm = None
_saver: SqliteSaver | None = None


def get_checkpointer() -> SqliteSaver:
    """初始化 SqliteSaver 并返回（模块级单例，保持连接存活）"""
    global _cm, _saver
    if _saver is None:
        logger.info(f"初始化 SqliteSaver: {Config.CHECKPOINTER_DB_PATH}")
        # from_conn_string 返回 context manager（新版本 LangGraph），手动管理生命周期
        _cm = SqliteSaver.from_conn_string(Config.CHECKPOINTER_DB_PATH)
        _saver = _cm.__enter__()
    return _saver
