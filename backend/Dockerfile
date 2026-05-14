# NeuralFlow 后端 Dockerfile
# 基于 Python 3.11 slim 镜像，减小镜像体积
FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖（psycopg2 需要 libpq）
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 先复制依赖文件，利用 Docker 缓存层
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目源码
COPY . .

# 创建数据目录（SQLite 模式下使用）
RUN mkdir -p data trained_models datasets

# 暴露端口
EXPOSE 8000

# 启动命令：使用 uvicorn 运行，绑定所有网络接口
# --workers 1 保证单容器单进程，水平扩展由 docker-compose scale 控制
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
