#!/bin/sh
cd /app
alembic upgrade head
cd /app/src
exec uvicorn main:app --host 0.0.0.0 --port 8000