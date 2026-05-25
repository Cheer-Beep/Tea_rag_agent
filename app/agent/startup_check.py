# 本模块负责：应用启动自检，验证 ChromaDB 知识库非空、API Key 是否配置

from chromadb import PersistentClient

from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)


class StartupStatus:
    """启动检查结果"""
    def __init__(self):
        self.checks: dict[str, tuple[bool, str]] = {}

    def add(self, name: str, passed: bool, message: str):
        self.checks[name] = (passed, message)

    @property
    def all_passed(self) -> bool:
        return all(passed for passed, _ in self.checks.values())

    def format_report(self) -> str:
        lines = ["启动自检报告：", "-" * 40]
        for name, (passed, message) in self.checks.items():
            icon = "[PASS]" if passed else "[FAIL]"
            lines.append(f"  {icon} {name}: {message}")
        lines.append("-" * 40)
        if self.all_passed:
            lines.append("全部检查通过")
        else:
            lines.append("存在未通过的检查项，请参考上方提示进行配置")
        return "\n".join(lines)


def run_startup_checks() -> StartupStatus:
    """执行启动自检并返回状态"""
    status = StartupStatus()

    # 1. 检查 LLM API Key
    if Config.LLM_PROVIDER == "aliyun":
        if Config.DASHSCOPE_API_KEY:
            status.add("LLM API Key (DashScope)", True, "已配置")
        else:
            status.add(
                "LLM API Key (DashScope)", False,
                "未配置 DASHSCOPE_API_KEY，请在 .env 文件中设置"
            )
    elif Config.LLM_PROVIDER == "ollama":
        status.add("LLM (Ollama)", True, f"使用本地模型 {Config.OLLAMA_MODEL}")

    # 2. 检查 ChromaDB 知识库
    try:
        client = PersistentClient(path=Config.CHROMA_PERSIST_DIR)
        collection = client.get_collection("tea_knowledge")
        count = collection.count()
        if count > 0:
            status.add("ChromaDB 知识库", True, f"已就绪，共 {count} 个文档分块")
        else:
            status.add(
                "ChromaDB 知识库", False,
                "知识库为空，请先运行: uv run python scripts/ingest_knowledge.py"
            )
    except Exception as e:
        status.add("ChromaDB 知识库", False, f"无法连接: {e}")

    # 3. 检查外部 API（温和提示，不阻塞）
    if Config.WEATHER_API_KEY:
        status.add("天气 API", True, "已配置")
    else:
        status.add("天气 API", False, "未配置 WEATHER_API_KEY，S4 天气推荐不可用")

    if Config.AMAP_API_KEY:
        status.add("高德地图 API", True, "已配置")
    else:
        status.add("高德地图 API", False, "未配置 AMAP_API_KEY，S5 茶馆搜索不可用")

    if Config.TAVILY_API_KEY:
        status.add("Tavily 联网搜索", True, "已配置")
    else:
        status.add("Tavily 联网搜索", False, "未配置 TAVILY_API_KEY，S3 联网搜索不可用")

    logger.info("\n" + status.format_report())
    return status
