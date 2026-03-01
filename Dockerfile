FROM python:3.11-slim

WORKDIR /app

# 의존성 설치
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 앱 코드 복사
COPY backend/ ./backend/
COPY frontend/ ./frontend/
COPY data/ ./data/

# 환경변수 기본값
ENV PORT=8000
ENV AGI_DATA_DIR=/app/data

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000"]
