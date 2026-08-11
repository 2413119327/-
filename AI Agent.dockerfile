# 使用轻量级的 Python 3.11 镜像
FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 先复制依赖文件并安装，这样改动代码时不会重复安装依赖（利用 Docker 缓存）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 把当前目录下所有文件拷贝进去
COPY . .

# 告诉 Docker 这个容器会监听 8501 端口（Streamlit 默认端口）
EXPOSE 8501

# 健康检查：每隔 30 秒访问一次首页，如果失败就认为容器不健康
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD curl -f http://localhost:8501/ || exit 1

# 容器启动时运行 Streamlit 界面
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]