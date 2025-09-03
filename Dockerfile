FROM python:3.9.6-slim

WORKDIR /app

# Установим компиляторы и зависимости для сборки pyswisseph
RUN apt-get update && \
    apt-get install -y gcc build-essential && \
    rm -rf /var/lib/apt/lists/*

# Установим только нужные зависимости для backend
COPY requirements/dev.txt /app/requirements.txt
RUN pip install --upgrade pip && \
    pip install -r /app/requirements.txt

# Копируем исходники
COPY src/ /app/src/
COPY alembic.ini /app/
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

WORKDIR /app/src

EXPOSE 8000

CMD ["python", "main.py"]