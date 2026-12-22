FROM node:22-bookworm-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/public ./public
COPY frontend/src ./src
RUN npm run build

FROM python:3.12.0-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY manage.py ./
COPY djangoproj ./djangoproj
COPY djangoapp ./djangoapp
COPY frontend/static ./frontend/static
COPY --from=frontend /frontend/build ./frontend/build

RUN DJANGO_ENV=local DJANGO_SECRET_KEY=build-only-placeholder python manage.py makemigrations --check --dry-run \
    && DJANGO_ENV=local DJANGO_SECRET_KEY=build-only-placeholder python manage.py collectstatic --noinput

EXPOSE 8000
CMD ["gunicorn", "--bind", ":8000", "--workers", "3", "djangoproj.wsgi"]
