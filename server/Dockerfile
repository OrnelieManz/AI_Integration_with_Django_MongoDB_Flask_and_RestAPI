FROM node:22-bookworm-slim@sha256:c88745c2d38bc82ba20d2bdfdb18423b1d2b8968dbcfc6dbae140044ed14b31e AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/public ./public
COPY frontend/src ./src
RUN npm run build

FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements.lock ./
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.lock
COPY manage.py ./
COPY djangoproj ./djangoproj
COPY djangoapp ./djangoapp
COPY frontend/static ./frontend/static
COPY --from=frontend /frontend/build ./frontend/build

RUN DJANGO_ENV=local DJANGO_SECRET_KEY=build-only-placeholder python manage.py makemigrations --check --dry-run \
    && DJANGO_ENV=local DJANGO_SECRET_KEY=build-only-placeholder python manage.py collectstatic --noinput

EXPOSE 8000
CMD ["gunicorn", "--bind", ":8000", "--workers", "3", "djangoproj.wsgi"]
