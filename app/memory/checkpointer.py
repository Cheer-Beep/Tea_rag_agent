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
        # WAL 模式：允许并发读 + 单写者共存，避免 "database is locked"
        # busy_timeout 5s：写冲突时等待而非立即报错
        _saver.conn.execute("PRAGMA journal_mode=WAL")
        _saver.conn.execute("PRAGMA busy_timeout=5000")
        logger.info("SqliteSaver 初始化完成（WAL 模式 + busy_timeout 5s）")
    return _saver
