FROM python:3.11-slim

WORKDIR /app

# On copie le module partagé + le service (le contexte de build est la racine du projet)
COPY shared/ ./shared/
COPY client-service/ ./client-service/

RUN pip install --no-cache-dir -r client-service/requirements.txt

WORKDIR /app/client-service
EXPOSE 8001
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
