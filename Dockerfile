FROM python:3.12-slim
WORKDIR /app
COPY requirements-ai.txt requirements-app.txt ./
RUN pip install --no-cache-dir -r requirements-app.txt && useradd --create-home appuser
COPY *.py knowledge_base.json ./
COPY sample_logs/complex/ ./sample_logs/complex/
COPY system_validation/ ./system_validation/
USER appuser
EXPOSE 8000 8501
CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8000"]
