# API notes

The FastAPI OpenAPI interface is available at `/docs` while the backend is running. JSON endpoints under `/api` require `Authorization: Bearer <access_token>` unless noted. A token is returned from login and expires according to `ACCESS_TOKEN_MINUTES`.

| Area | Endpoints |
| --- | --- |
| Session | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` |
| Dashboard | `GET /api/dashboard/overview`, `GET /api/dashboard/traffic-summary` |
| Intersections | `GET/POST /api/intersections`, `GET/PUT/DELETE /api/intersections/{id}` |
| Cameras | `GET/POST /api/cameras`, `PUT/DELETE /api/cameras/{id}`, `POST /api/cameras/{id}/test` |
| Detection | `POST /api/detection/upload`, `GET /api/detection/results` |
| Traffic | `GET /api/traffic/live`, `/history`, `/congestion` |
| Simulation | `POST /api/simulation/recommendation`, `POST /api/simulation/emergency`, `GET /api/simulation/history` |
| Alerts | `GET /api/alerts`, `POST /api/alerts/{id}/acknowledge`, `POST /api/alerts/{id}/resolve` |
| Reports | `GET /api/reports`, `POST /api/reports/export?kind=intersection-status` (CSV) |
| Administration | `GET /api/admin/users`, `PATCH /api/admin/users/{id}?role=viewer` |
| Live events | `WS /api/ws/live?token=<access_token>` |

Intersection and camera create/update/delete and user administration require the `administrator` role. Camera create/update responses omit private URLs and credentials; credentials are encrypted at rest. A camera connection test currently reports offline until a trusted server-side stream gateway exists. Uploaded videos are held in the configured upload directory; jobs clearly report unavailable when YOLO is not installed or weights are missing.

## Error responses

Validation errors use HTTP 422, missing resources use 404, bad credentials or expired tokens use 401, permission failures use 403, upload type/size errors use 415/413, and login throttling uses 429. API errors return a `detail` message.

