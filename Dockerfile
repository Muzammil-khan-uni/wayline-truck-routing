FROM node:24-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --include=dev --no-audit --no-fund
COPY frontend/index.html frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/src/ ./src/
COPY frontend/public/ ./public/
RUN npm run build

FROM python:3.12-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
COPY backend/requirements.txt backend/requirements.txt
RUN python -m pip install --no-cache-dir -r backend/requirements.txt && python -m pip check
COPY backend/ backend/
COPY --from=frontend /build/dist/ frontend/dist/
COPY tests/hosting_checks.py tests/railway_checks.py tests/
RUN python backend/manage.py test planner.tests --pythonpath backend && python tests/hosting_checks.py && python tests/railway_checks.py
ENV WAYLINE_PLATFORM=railway WAYLINE_MODE=live DJANGO_DEBUG=false PORT=8080
EXPOSE 8080
USER 10001:10001
CMD ["python", "backend/serve.py"]
