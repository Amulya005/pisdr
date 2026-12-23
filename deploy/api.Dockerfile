FROM python:3.12-slim
WORKDIR /app
COPY requirements-lock.txt requirements-api.txt ./
RUN grep -v '^streamlit' requirements-api.txt > /tmp/api.txt && pip install --no-cache-dir -r requirements-lock.txt -r /tmp/api.txt
COPY src/ src/
COPY configs/ configs/
ENV OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
CMD ["uvicorn","pisdr.product:app","--app-dir","src","--host","0.0.0.0","--no-access-log","--limit-concurrency","24"]
