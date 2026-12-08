# TRAFFIC AI — Smart Traffic Intelligence

A local-first traffic monitoring and simulation platform. The included dataset is **DEMO** data and is never represented as live road telemetry. Signal timings are recommendations for simulation and must not be connected to public-road controllers.

## Run locally

Requirements: Python 3.11+, Node.js 20+, and npm. PostgreSQL is optional; SQLite is the default.

1. Copy `.env.example` to `.env` and change `SECRET_KEY` before using this outside a local demo.
2. Start the API:

   ```powershell
   cd backend
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

3. In another terminal, start the UI:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

Open http://localhost:5173. API docs are at https://traffic-ai-ijhe.onrender.com. Local demo login: `admin@traffic.ai` / `TrafficDemo!2026`.

## What is implemented

- Responsive operations dashboard with API-backed summary, charts, alerts and intersection status.
- Login/token authentication, role-aware API, initial administrator seed account.
- Persistent intersection and camera CRUD, connection test endpoint, camera secret fields never returned by API.
- OpenStreetMap/Leaflet map for configured intersection coordinates. Seed points are labelled demo locations.
- Signal timing recommendation algorithm with minimum/maximum greens, mutually exclusive phases and clearance intervals. It only runs a simulator.
- Video upload validation and asynchronous detection job API. Install optional `vision` dependencies and provide YOLO weights to enable inference; missing weights are reported as unavailable rather than simulated detections.
- Alert acknowledgement/resolution, CSV report export, WebSocket status/events with polling-capable REST endpoints.
- Docker Compose setup, SQLAlchemy models and Alembic migration baseline.

The demo dataset is seeded on first run. Empty datasets are valid and return empty states. No fake camera video is served.

## Optional YOLO inference

Install `pip install -r requirements-vision.txt`, put compatible Ultralytics weights at the path configured by `YOLO_MODEL_PATH`, and upload an MP4/AVI/MOV/MKV file from Video Analysis. The worker samples frames and uses Ultralytics tracking with ByteTrack when installed. Inference depends on the selected model, host resources, and camera/video quality; it is not a calibrated traffic measurement.

## PostgreSQL and deployment

Set `DATABASE_URL=postgresql+psycopg://user:password@host:5432/traffic_ai` and install `psycopg[binary]`. Run migrations with `alembic upgrade head` from `backend`. Use HTTPS, a strong secret, a private upload volume and a restricted `FRONTEND_ORIGINS` in hosted deployments. The included Compose file starts API, UI and PostgreSQL for a local deployment.

For Docker Compose, copy `.env.example` to `.env`, replace `SECRET_KEY`, then run `docker compose up --build`. The UI is served at http://localhost:8080 and the API at https://traffic-ai-ijhe.onrender.com.

## Signal algorithm and limits

Each lane demand is `max(0, vehicle_count) / max(1, lane_capacity)`. Demand is capped at 1.0. Phase demand is the mean of its lane demands. Configurable clearance time is reserved, then remaining green time is distributed proportionally across non-conflicting phases, with each phase clamped to minimum/maximum bounds. Any normalization remainder is distributed without exceeding the maximum. Each phase receives yellow and all-red clearance. Green groups are disjoint by construction. This is an educational recommendation and does not model pedestrian intervals, turning conflicts, legal standards or an engineered controller plan.

Congestion is a normalized indicator based on observed count/capacity and optional occupancy. It is not a complete measurement of real-world delay or queue length. Predictions are not enabled until a sufficient observed dataset is available.

## Tests

Run backend checks: `cd backend && pytest`. Run frontend component checks and production build: `cd frontend && npm test` and `npm run build`.

## Known limitations

- Demo charts and sample intersections are clearly labelled and use a seeded Bengaluru sample. No live public traffic feed is configured.
- Live camera gateways and browser previews are not included. Camera source records stay offline until a trusted gateway is deployed.
- YOLO inference is optional and has not been bundled with pretrained weights. A compatible model file and `requirements-vision.txt` are needed for detections.
- Video jobs report progress at job level but do not yet render annotated video overlays in the browser or support pause/resume controls.
- Traffic prediction stays unavailable until sufficient measured history is stored. No synthetic prediction is displayed.
- Congestion uses normalized vehicle count/capacity. It does not calculate calibrated queue length, travel time, occupancy or delay.
- The emergency priority module records a proposed educational clearance plan only. It has no emergency vehicle integration or signal controller link.
- Redis, GPU scheduling, full audit log coverage and production-grade multi-tenant organization management are not enabled in this local starter.

