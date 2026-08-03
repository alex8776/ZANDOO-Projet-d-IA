FROM python:3.11-slim

WORKDIR /app

COPY shared/ ./shared/
COPY vendor-service/ ./vendor-service/

RUN pip install --no-cache-dir -r vendor-service/requirements.txt

WORKDIR /app/vendor-service
EXPOSE 8002
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002"]
