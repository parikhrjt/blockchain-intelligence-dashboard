#!/bin/sh
set -e
echo "Starting Blockchain Intelligence API..."
exec uvicorn app.api.main:app --host 0.0.0.0 --port 8000
