# Deployment guide

## Container deployment

1. Set a strong `SECRET_KEY`, production `FRONTEND_ORIGINS`, private upload volume, and PostgreSQL password in the deployment environment.
2. Build and run `docker compose up --build`. The API container applies Alembic migrations before startup. Keep PostgreSQL and the upload volume private.
3. Configure HTTPS at the platform proxy. Do not publish RTSP endpoints or upload storage as static files.
4. Add compatible YOLO weights to the mounted `ml/models` directory only if video inference is enabled. Restrict upload limits and worker concurrency to the host capacity.

## Split frontend and backend hosting

- Host `backend/` as a Python service or container with Python 3.12. Set `DATABASE_URL`, `SECRET_KEY`, `FRONTEND_ORIGINS`, `UPLOAD_DIR`, and optional `YOLO_MODEL_PATH`. Run `alembic upgrade head` before starting `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Host `frontend/` as a static Vite site. Build with `npm run build`, publish `dist/`, and set `VITE_API_URL` to the public API origin at build time. Configure SPA fallback to `index.html` and set the API CORS origin to the exact frontend domain.
- Use persistent disk for uploads and a managed PostgreSQL service. Back up database records and uploaded media under the host's retention policy.

Production deployments should provide an authorized camera gateway, TLS, a secret manager, rate limits at the edge, log retention controls, monitoring, and a traffic-engineer review process before relying on any recommendations.
