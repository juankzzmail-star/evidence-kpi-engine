FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml ./
COPY ekpi ./ekpi
COPY config ./config
COPY data ./data
RUN pip install --no-cache-dir .

EXPOSE 8000
CMD ["uvicorn", "ekpi.api:app", "--host", "0.0.0.0", "--port", "8000"]
