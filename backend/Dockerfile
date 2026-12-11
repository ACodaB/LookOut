FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY data/demo ./data/demo
ENV DEMO_MODE=true \
    DATABASE_URL=sqlite:///./data/demo/demo.db \
    SEARCH_INDEX_DIR=./data/demo/search_index
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
