# 本模块负责：应用入口，将 FastAPI 实例从 app 包重导出，便于 uvicorn 启动
from app.main import app
