# 本模块负责：从 .env 文件和环境变量中读取全部配置，提供统一入口

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """应用配置，所有配置项通过环境变量读取，绝不硬编码"""

    # LLM
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "aliyun")
    DASHSCOPE_API_KEY: str | None = os.getenv("DASHSCOPE_API_KEY")
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen3:4b")

    # Embedding
    EMBEDDING_PROVIDER: str = os.getenv("EMBEDDING_PROVIDER", "aliyun")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-v4")

    # External API Keys
    WEATHER_API_KEY: str | None = os.getenv("WEATHER_API_KEY")
    AMAP_API_KEY: str | None = os.getenv("AMAP_API_KEY")
    TAVILY_API_KEY: str | None = os.getenv("TAVILY_API_KEY")

    # Paths
    CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma_data")
    CHECKPOINTER_DB_PATH: str = os.getenv("CHECKPOINTER_DB_PATH", "./data/checkpoints.db")

    # Service
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "9000"))
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS") or "*"  # 空值时兜底为 *，生产部署改为具体域名
