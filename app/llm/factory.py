# 本模块负责：LLM 和 Embedding 工厂，支持阿里云百炼 / Ollama 切换

from langchain_community.chat_models.tongyi import ChatTongyi
from langchain_ollama import ChatOllama
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_community.embeddings import OllamaEmbeddings
from langchain_core.language_models import BaseChatModel
from langchain_core.embeddings import Embeddings

from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)


def get_llm(temperature: float = 0.7, streaming: bool = False) -> BaseChatModel:
    """根据 LLM_PROVIDER 返回对应的 LLM 实例"""
    if Config.LLM_PROVIDER == "aliyun":
        logger.info("使用阿里云百炼 LLM (qwen-plus)")
        return ChatTongyi(
            model="qwen-plus",
            dashscope_api_key=Config.DASHSCOPE_API_KEY,
            temperature=temperature,
            streaming=streaming,
        )
    elif Config.LLM_PROVIDER == "ollama":
        logger.info(f"使用本地 Ollama LLM: {Config.OLLAMA_MODEL}")
        return ChatOllama(
            model=Config.OLLAMA_MODEL,
            base_url=Config.OLLAMA_BASE_URL,
            temperature=temperature,
        )
    else:
        raise ValueError(f"不支持的 LLM_PROVIDER: {Config.LLM_PROVIDER}")


def get_embedding() -> Embeddings:
    """根据 EMBEDDING_PROVIDER 返回对应的 Embedding 实例"""
    if Config.EMBEDDING_PROVIDER == "aliyun":
        logger.info(f"使用阿里云百炼 Embedding: {Config.EMBEDDING_MODEL}")
        return DashScopeEmbeddings(
            model=Config.EMBEDDING_MODEL,
            dashscope_api_key=Config.DASHSCOPE_API_KEY,
        )
    elif Config.EMBEDDING_PROVIDER == "ollama":
        logger.info(f"使用本地 Ollama Embedding: {Config.OLLAMA_MODEL}")
        return OllamaEmbeddings(
            model=Config.OLLAMA_MODEL,
            base_url=Config.OLLAMA_BASE_URL,
        )
    else:
        raise ValueError(f"不支持的 EMBEDDING_PROVIDER: {Config.EMBEDDING_PROVIDER}")
