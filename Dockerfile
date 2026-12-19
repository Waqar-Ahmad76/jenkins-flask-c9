FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .


RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 5000


CMD ["gunicorn", "--bind", "127.0.0.1:5000", "--access-logfile", "/app/access.log", "app:app"]
