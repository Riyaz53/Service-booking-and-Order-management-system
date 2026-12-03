# Backend image: Python + our FastAPI app

FROM python:3.12-slim

# Don't write .pyc files, and show print/log output straight away
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install libraries first. Docker caches this step, so it only re-runs
# when requirements.txt changes (not on every code change).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the code
COPY . .

# Run as a normal user, not root (safer if the app is ever compromised)
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

# On start: update the database schema, add demo data (skips if it exists), start the server
CMD ["sh", "-c", "alembic upgrade head && python -m scripts.seed && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
