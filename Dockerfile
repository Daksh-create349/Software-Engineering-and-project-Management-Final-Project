FROM python:3.11-slim
WORKDIR /srv/certiseva
COPY backend/requirements.txt backend/requirements.txt
RUN python -m pip install --no-cache-dir -r backend/requirements.txt
COPY backend/app backend/app
COPY frontend frontend
RUN mkdir /data && chown 65532:65532 /data
ENV CERTISEVA_DATA=/data PYTHONDONTWRITEBYTECODE=1
USER 65532:65532
WORKDIR /srv/certiseva/backend
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]

