FROM python:3.12-slim
WORKDIR /app
COPY telemetry_ml/requirements.txt .
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r requirements.txt
COPY telemetry_ml/*.py telemetry_ml/
RUN python -m telemetry_ml.train
EXPOSE 8000
CMD ["uvicorn","telemetry_ml.api:app","--host","0.0.0.0"]
