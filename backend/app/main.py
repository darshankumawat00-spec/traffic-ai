from datetime import datetime, timezone
from pathlib import Path
import asyncio
import csv
import io
import secrets

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Header,
    HTTPException,
    Query,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    encrypt_secret,
    hash_password,
    verify_password,
)
from app.database import SessionLocal, get_db
from app.models.entities import (
    Alert,
    Camera,
    DetectionRun,
    Intersection,
    SimulationRecord,
    User,
)
from app.schemas.core import (
    CameraIn,
    EmergencyRequest,
    IntersectionIn,
    LoginIn,
    RecommendationIn,
    RegisterIn,
    UserOut,
)
from app.seed import seed_database
from app.services.simulation import recommend_timings
from app.services.vision.detector import process_detection


# =====================================================
# APPLICATION
# =====================================================

app = FastAPI(
    title="TRAFFIC AI API",
    version="1.0.0",
    description=(
        "Traffic monitoring and simulation API. "
        "Recommendations never control public-road signals."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

login_attempts: dict[str, list[float]] = {}


# =====================================================
# STARTUP
# =====================================================

@app.on_event("startup")
def startup():
    seed_database()
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)


# =====================================================
# AUTHENTICATION
# =====================================================

def authenticated_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Sign in to continue.",
        )

    payload = decode_access_token(
        authorization.removeprefix("Bearer ")
    )

    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Your session has expired. Sign in again.",
        )

    user = db.scalar(
        select(User).where(
            User.email == payload.get("sub"),
            User.is_active.is_(True),
        )
    )

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Account is unavailable.",
        )

    return user


def require_admin(
    user: User = Depends(authenticated_user),
) -> User:

    if user.role != "administrator":
        raise HTTPException(
            status_code=403,
            detail="Administrator role required.",
        )

    return user


# =====================================================
# HEALTH
# =====================================================

@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "mode": "demo" if settings.demo_mode else "configured",
        "time": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/")
def root():
    return {
        "status": "ok",
        "message": "Traffic AI API is running",
    }


# =====================================================
# AUTH ROUTES
# =====================================================

@app.post("/api/auth/register", status_code=201)
def register(
    data: RegisterIn,
    db: Session = Depends(get_db),
):

    if db.scalar(
        select(User).where(User.email == data.email.lower())
    ):
        raise HTTPException(
            status_code=409,
            detail="An account with that email already exists.",
        )

    user = User(
        email=data.email.lower(),
        name=data.name,
        role="viewer",
        password_hash=hash_password(data.password),
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "access_token": create_access_token(user.email, user.role),
        "token_type": "bearer",
        "user": UserOut.model_validate(user),
    }


@app.post("/api/auth/login")
def login(
    data: LoginIn,
    request: Request,
    db: Session = Depends(get_db),
):

    now = datetime.now(timezone.utc).timestamp()

    client_key = (
        request.client.host
        if request.client
        else "unknown"
    )

    recent = [
        stamp
        for stamp in login_attempts.get(client_key, [])
        if now - stamp < 60
    ]

    if len(recent) >= 10:
        raise HTTPException(
            status_code=429,
            detail="Too many sign-in attempts. Wait a minute and try again.",
        )

    user = db.scalar(
        select(User).where(
            User.email == data.email.lower()
        )
    )

    if (
        not user
        or not user.is_active
        or not verify_password(data.password, user.password_hash)
    ):
        login_attempts[client_key] = recent + [now]

        raise HTTPException(
            status_code=401,
            detail="Email or password is incorrect.",
        )

    login_attempts.pop(client_key, None)

    return {
        "access_token": create_access_token(user.email, user.role),
        "token_type": "bearer",
        "user": UserOut.model_validate(user),
    }


@app.get("/api/auth/me", response_model=UserOut)
def me(
    user: User = Depends(authenticated_user),
):
    return user


# =====================================================
# ADMIN
# =====================================================

@app.get("/api/admin/users")
def admin_users(
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):

    rows = db.scalars(
        select(User).order_by(User.id)
    ).all()

    return [
        {
            "id": row.id,
            "name": row.name,
            "email": row.email,
            "role": row.role,
            "is_active": row.is_active,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


@app.patch("/api/admin/users/{user_id}")
def update_admin_user(
    user_id: int,
    role: str | None = None,
    is_active: bool | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):

    target = db.get(User, user_id)

    if not target:
        raise HTTPException(404, "User not found.")

    allowed_roles = {
        "administrator",
        "traffic_analyst",
        "monitoring_operator",
        "viewer",
    }

    if role is not None:
        if role not in allowed_roles:
            raise HTTPException(422, "Choose a supported role.")

        if target.id == user.id and role != "administrator":
            raise HTTPException(
                422,
                "You cannot remove your own administrator role.",
            )

        target.role = role

    if is_active is not None:
        if target.id == user.id and not is_active:
            raise HTTPException(
                422,
                "You cannot disable your own administrator account.",
            )

        target.is_active = is_active

    db.commit()

    return {
        "id": target.id,
        "name": target.name,
        "email": target.email,
        "role": target.role,
        "is_active": target.is_active,
    }


# =====================================================
# INTERSECTIONS
# =====================================================

def intersection_out(row: Intersection):

    lanes = row.lane_data or []

    density = (
        min(
            100,
            round(
                sum(x.get("count", 0) for x in lanes)
                / max(
                    1,
                    sum(x.get("capacity", 1) for x in lanes),
                )
                * 100,
            ),
        )
        if lanes
        else 0
    )

    congestion = (
        "severe" if density >= 80
        else "high" if density >= 65
        else "moderate" if density >= 40
        else "low"
    )

    return {
        "id": row.id,
        "name": row.name,
        "city": row.city,
        "latitude": row.latitude,
        "longitude": row.longitude,
        "roads": row.roads,
        "lane_data": lanes,
        "monitoring": row.monitoring,
        "camera_count": len(row.cameras),
        "density": density,
        "congestion": congestion,
        "demo": row.demo,
        "last_update": row.created_at.isoformat(),
    }


@app.get("/api/intersections")
def list_intersections(
    city: str | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    query = (
        select(Intersection)
        .order_by(Intersection.id)
        .offset(offset)
        .limit(limit)
    )

    if city:
        query = query.where(
            Intersection.city.ilike(f"%{city}%")
        )

    return [
        intersection_out(i)
        for i in db.scalars(query).all()
    ]


@app.post("/api/intersections", status_code=201)
def create_intersection(
    data: IntersectionIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):

    row = Intersection(
        **data.model_dump(),
        demo=False,
    )

    db.add(row)
    db.commit()
    db.refresh(row)

    return intersection_out(row)


@app.get("/api/intersections/{intersection_id}")
def get_intersection(
    intersection_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    row = db.get(Intersection, intersection_id)

    if not row:
        raise HTTPException(404, "Intersection not found.")

    return intersection_out(row)


@app.put("/api/intersections/{intersection_id}")
def update_intersection(
    intersection_id: int,
    data: IntersectionIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):

    row = db.get(Intersection, intersection_id)

    if not row:
        raise HTTPException(404, "Intersection not found.")

    for key, value in data.model_dump().items():
        setattr(row, key, value)

    row.demo = False

    db.commit()
    db.refresh(row)

    return intersection_out(row)


@app.delete("/api/intersections/{intersection_id}", status_code=204)
def delete_intersection(
    intersection_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):

    row = db.get(Intersection, intersection_id)

    if not row:
        raise HTTPException(404, "Intersection not found.")

    db.delete(row)
    db.commit()


# =====================================================
# CAMERAS
# =====================================================

def camera_out(row: Camera):

    return {
        "id": row.id,
        "name": row.name,
        "camera_code": row.camera_code,
        "intersection_id": row.intersection_id,
        "intersection": (
            row.intersection.name
            if row.intersection
            else None
        ),
        "source_type": row.source_type,
        "stream_configured": bool(row.stream_url),
        "status": row.status if row.enabled else "disabled",
        "enabled": row.enabled,
        "last_connected": (
            row.last_connected.isoformat()
            if row.last_connected
            else None
        ),
    }


@app.get("/api/cameras")
def cameras(
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    return [
        camera_out(x)
        for x in db.scalars(
            select(Camera).order_by(Camera.id)
        ).all()
    ]


@app.post("/api/cameras", status_code=201)
def create_camera(
    data: CameraIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):

    row = Camera(
        name=data.name,
        camera_code=data.camera_code,
        intersection_id=data.intersection_id,
        source_type=data.source_type,
        stream_url=data.stream_url,
        secret_encrypted=encrypt_secret(data.credential),
        enabled=data.enabled,
        status="offline",
    )

    db.add(row)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            409,
            "Camera ID already exists or the selected intersection is invalid.",
        )

    db.refresh(row)

    return camera_out(row)


@app.put("/api/cameras/{camera_id}")
def update_camera(
    camera_id: int,
    data: CameraIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):

    row = db.get(Camera, camera_id)

    if not row:
        raise HTTPException(404, "Camera not found.")

    for key, value in data.model_dump(exclude={"credential"}).items():
        setattr(row, key, value)

    if data.credential:
        row.secret_encrypted = encrypt_secret(data.credential)

    db.commit()
    db.refresh(row)

    return camera_out(row)


@app.delete("/api/cameras/{camera_id}", status_code=204)
def delete_camera(
    camera_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):

    row = db.get(Camera, camera_id)

    if not row:
        raise HTTPException(404, "Camera not found.")

    db.delete(row)
    db.commit()


@app.post("/api/cameras/{camera_id}/test")
def test_camera(
    camera_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):

    row = db.get(Camera, camera_id)

    if not row:
        raise HTTPException(404, "Camera not found.")

    return {
        "camera_id": row.id,
        "status": "offline",
        "tested_at": datetime.now(timezone.utc).isoformat(),
        "message": (
            "No browser preview is available. Configure an authorized "
            "backend stream gateway to test live transport."
        ),
    }


# =====================================================
# DASHBOARD
# =====================================================

@app.get("/api/dashboard/overview")
def dashboard(
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    intersections = db.scalars(select(Intersection)).all()
    cameras_list = db.scalars(select(Camera)).all()

    alerts_list = db.scalars(
        select(Alert)
        .order_by(Alert.created_at.desc())
        .limit(5)
    ).all()

    items = [intersection_out(i) for i in intersections]

    return {
        "demo": settings.demo_mode,
        "monitoring": "SIMULATION",
        "intersections": len(intersections),
        "active_cameras": sum(
            c.status == "online" and c.enabled
            for c in cameras_list
        ),
        "total_cameras": len(cameras_list),
        "vehicles_detected": sum(
            x.get("count", 0)
            for i in intersections
            for x in (i.lane_data or [])
        ),
        "average_density": round(
            sum(x["density"] for x in items)
            / max(1, len(items))
        ),
        "congested_roads": sum(
            x["congestion"] in ("high", "severe")
            for x in items
        ),
        "active_alerts": sum(
            a.status == "unread"
            for a in alerts_list
        ),
        "uptime": "Demo session",
        "traffic_trend": [
            {
                "time": f"{hour:02d}:00",
                "vehicles": 42 + (hour * 17) % 66,
                "density": 24 + (hour * 11) % 58,
            }
            for hour in range(8, 19)
        ],
        "vehicle_distribution": [
            {"name": "Car", "value": 58},
            {"name": "Motorcycle", "value": 21},
            {"name": "Bus", "value": 9},
            {"name": "Truck", "value": 12},
        ],
        "intersections_data": items,
        "alerts": [
            {
                "id": a.id,
                "title": a.title,
                "description": a.description,
                "severity": a.severity,
                "status": a.status,
                "intersection": a.intersection_name,
                "simulated": a.simulated,
                "created_at": a.created_at.isoformat(),
            }
            for a in alerts_list
        ],
    }


@app.get("/api/dashboard/traffic-summary")
def traffic_summary(
    user: User = Depends(authenticated_user),
    db: Session = Depends(get_db),
):
    return dashboard(db, user)


# =====================================================
# TRAFFIC
# =====================================================

@app.get("/api/traffic/live")
def traffic_live(
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    return {
        "demo": settings.demo_mode,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "intersections": [
            intersection_out(i)
            for i in db.scalars(select(Intersection)).all()
        ],
    }


@app.get("/api/traffic/history")
def traffic_history(
    user: User = Depends(authenticated_user),
):

    return {
        "demo": settings.demo_mode,
        "items": [],
        "message": (
            "Historical measurements will appear after detections "
            "or authorized traffic integrations are configured."
        ),
    }


@app.get("/api/traffic/congestion")
def traffic_congestion(
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    return {
        "demo": settings.demo_mode,
        "formula": (
            "normalized count/capacity; "
            "optional occupancy is not yet configured"
        ),
        "items": [
            intersection_out(i)
            for i in db.scalars(select(Intersection)).all()
        ],
    }


# =====================================================
# SIMULATION
# =====================================================

@app.post("/api/simulation/recommendation")
def simulation_recommendation(
    data: RecommendationIn,
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    try:
        result = recommend_timings(data.model_dump())
    except ValueError as exc:
        raise HTTPException(422, str(exc))

    record = SimulationRecord(
        intersection_name=data.intersection_name,
        input_data=data.model_dump(),
        recommendation=result,
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    result["id"] = record.id

    return result


@app.get("/api/simulation/history")
def simulation_history(
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    rows = db.scalars(
        select(SimulationRecord)
        .order_by(SimulationRecord.created_at.desc())
        .limit(50)
    ).all()

    return [
        {
            "id": x.id,
            "intersection_name": x.intersection_name,
            "recommendation": x.recommendation,
            "created_at": x.created_at.isoformat(),
        }
        for x in rows
    ]


@app.post("/api/simulation/emergency")
def emergency_priority(
    data: EmergencyRequest,
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    intersection = db.get(Intersection, data.intersection_id)

    if not intersection:
        raise HTTPException(404, "Intersection not found.")

    plan = {
        "demo": True,
        "vehicle_type": data.vehicle_type,
        "route": data.route,
        "status": "simulated_request",
        "steps": [
            {
                "order": 1,
                "action": "Verify simulated route and approach",
            },
            {
                "order": 2,
                "action": "Hold conflicting simulated movements at all red",
            },
            {
                "order": 3,
                "action": "Allow authorized engineer review of clearance plan",
            },
            {
                "order": 4,
                "action": "Resume normal simulated phase schedule",
            },
        ],
        "note": (
            "Educational simulation only. No emergency vehicle was detected "
            "and no physical signal was changed."
        ),
    }

    record = SimulationRecord(
        intersection_name=intersection.name,
        input_data=data.model_dump(),
        recommendation=plan,
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        **plan,
    }


# =====================================================
# VIDEO DETECTION
# =====================================================

@app.post("/api/detection/upload", status_code=202)
async def detection_upload(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    allowed = {
        ".mp4",
        ".avi",
        ".mov",
        ".mkv",
        ".webm",
    }

    ext = Path(file.filename or "").suffix.lower()

    if ext not in allowed:
        raise HTTPException(
            415,
            "Upload an MP4, AVI, MOV, MKV or WebM video.",
        )

    max_bytes = settings.max_upload_mb * 1024 * 1024

    name = f"{secrets.token_hex(8)}{ext}"

    location = Path(settings.upload_dir) / name
    location.parent.mkdir(parents=True, exist_ok=True)

    size = 0
    header = b""

    with location.open("wb") as destination:

        while chunk := await file.read(1024 * 1024):

            size += len(chunk)

            if size > max_bytes:
                destination.close()
                location.unlink(missing_ok=True)

                raise HTTPException(
                    413,
                    f"Video exceeds the {settings.max_upload_mb} MB upload limit.",
                )

            if len(header) < 64:
                header += chunk[:64 - len(header)]

            destination.write(chunk)

    is_mp4 = (
        ext in {".mp4", ".mov"}
        and b"ftyp" in header[:64]
    )

    is_avi = (
        ext == ".avi"
        and header[:4] == b"RIFF"
        and header[8:12] == b"AVI "
    )

    is_matroska = (
        ext in {".mkv", ".webm"}
        and header.startswith(b"\x1aE\xdf\xa3")
    )

    if size < 128 or not (
        is_mp4 or is_avi or is_matroska
    ):
        location.unlink(missing_ok=True)

        raise HTTPException(
            400,
            "The upload does not have a supported video signature or is too small.",
        )

    run = DetectionRun(
        filename=file.filename or name,
        stored_path=str(location.resolve()),
        status="queued",
    )

    db.add(run)
    db.commit()
    db.refresh(run)

    background.add_task(process_detection, run.id)

    return {
        "id": run.id,
        "filename": run.filename,
        "status": run.status,
        "message": (
            "Video queued for analysis. "
            "Results require installed YOLO weights."
        ),
    }


@app.get("/api/detection/results")
def detection_results(
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    rows = db.scalars(
        select(DetectionRun)
        .order_by(DetectionRun.created_at.desc())
        .limit(50)
    ).all()

    return [
        {
            "id": r.id,
            "filename": r.filename,
            "status": r.status,
            "total_vehicles": r.total_vehicles,
            "counts": r.counts,
            "fps": r.fps,
            "error": r.error,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


# =====================================================
# ALERTS
# =====================================================

@app.get("/api/alerts")
def alerts(
    status: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    query = (
        select(Alert)
        .order_by(Alert.created_at.desc())
        .limit(200)
    )

    if status:
        query = query.where(Alert.status == status)

    return [
        {
            "id": a.id,
            "title": a.title,
            "description": a.description,
            "severity": a.severity,
            "status": a.status,
            "intersection": a.intersection_name,
            "simulated": a.simulated,
            "created_at": a.created_at.isoformat(),
        }
        for a in db.scalars(query).all()
    ]


@app.post("/api/alerts/{alert_id}/acknowledge")
def acknowledge_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    alert = db.get(Alert, alert_id)

    if not alert:
        raise HTTPException(404, "Alert not found.")

    alert.status = "acknowledged"
    db.commit()

    return {
        "id": alert.id,
        "status": alert.status,
    }


@app.post("/api/alerts/{alert_id}/resolve")
def resolve_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    alert = db.get(Alert, alert_id)

    if not alert:
        raise HTTPException(404, "Alert not found.")

    alert.status = "resolved"
    db.commit()

    return {
        "id": alert.id,
        "status": alert.status,
    }


# =====================================================
# REPORTS
# =====================================================

@app.get("/api/reports")
def reports(
    user: User = Depends(authenticated_user),
):

    return {
        "reports": [
            {
                "id": "daily-traffic",
                "name": "Daily traffic summary",
                "format": "CSV",
                "available": True,
            },
            {
                "id": "intersection-status",
                "name": "Intersection status",
                "format": "CSV",
                "available": True,
            },
        ]
    }


@app.post("/api/reports/export")
def export_report(
    kind: str = Query(default="intersection-status"),
    db: Session = Depends(get_db),
    user: User = Depends(authenticated_user),
):

    output = io.StringIO()
    writer = csv.writer(output)

    if kind == "intersection-status":

        writer.writerow([
            "intersection",
            "city",
            "density_percent",
            "congestion",
            "monitoring",
            "demo",
        ])

        for row in db.scalars(select(Intersection)).all():

            data = intersection_out(row)

            writer.writerow([
                row.name,
                row.city,
                data["density"],
                data["congestion"],
                row.monitoring,
                row.demo,
            ])

    elif kind == "alerts":

        writer.writerow([
            "title",
            "severity",
            "status",
            "intersection",
            "simulated",
            "created_at",
        ])

        for a in db.scalars(
            select(Alert).order_by(Alert.created_at.desc())
        ).all():

            writer.writerow([
                a.title,
                a.severity,
                a.status,
                a.intersection_name,
                a.simulated,
                a.created_at.isoformat(),
            ])

    else:
        raise HTTPException(
            422,
            "Choose intersection-status or alerts.",
        )

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": (
                f"attachment; filename=traffic-ai-{kind}.csv"
            )
        },
    )


# =====================================================
# WEBSOCKET LIVE TRAFFIC
# =====================================================

@app.websocket("/api/ws/live")
async def live_socket(
    websocket: WebSocket,
    token: str = Query(default=""),
):

    payload = decode_access_token(token)

    if not payload:
        await websocket.close(
            code=1008,
            reason="Authentication required",
        )
        return

    await websocket.accept()

    try:

        while True:

            db = SessionLocal()

            try:

                rows = db.scalars(
                    select(Intersection)
                ).all()

                await websocket.send_json({
                    "type": "live_update",
                    "demo": settings.demo_mode,
                    "time": datetime.now(timezone.utc).isoformat(),
                    "intersections": [
                        intersection_out(row)
                        for row in rows
                    ],
                })

            finally:
                db.close()

            await asyncio.sleep(15)

    except WebSocketDisconnect:
        return



# =====================================================
# END OF APPLICATION
# IMPORTANT: DO NOT CREATE ANOTHER FastAPI() BELOW THIS
# =====================================================