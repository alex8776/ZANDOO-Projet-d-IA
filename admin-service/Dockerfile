FROM python:3.11-slim

WORKDIR /app

COPY shared/ ./shared/
COPY admin-service/ ./admin-service/

RUN pip install --no-cache-dir -r admin-service/requirements.txt

WORKDIR /app/admin-service
EXPOSE 8003
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8003"]
