from app.api import app
import uvicorn
import os

if __name__ == "__main__":
    # 开发模式运行
    uvicorn.run(
        "app.api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # 开发时自动重载
        log_level="info"
    )