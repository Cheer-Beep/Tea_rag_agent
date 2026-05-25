# 本模块负责：LLM 和 Embedding 工厂，通过环境变量切换服务商
from app.llm.factory import get_llm, get_embedding

__all__ = ["get_llm", "get_embedding"]
