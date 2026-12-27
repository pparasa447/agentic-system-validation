FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY validation.py ./
COPY benchmark.py ./
COPY deploy/check.py deploy/
USER 10001:10001
CMD ["python","-m","deploy.check"]
