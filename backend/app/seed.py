from sqlalchemy import select

from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.entities import Alert, Camera, Intersection, User


def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.scalar(select(User).where(User.email == "admin@traffic.ai")) is None:
            db.add(User(email="admin@traffic.ai", name="Demo Administrator", role="administrator", password_hash=hash_password("TrafficDemo!2026")))
        intersections = db.scalars(select(Intersection)).all()
        if not intersections:
            demo = [
                Intersection(name="MG Road & Brigade", city="Bengaluru", latitude=12.9758, longitude=77.6068, roads=4, demo=True, lane_data=[{"name": "Northbound", "count": 18, "capacity": 40}, {"name": "Eastbound", "count": 31, "capacity": 40}, {"name": "Southbound", "count": 12, "capacity": 40}, {"name": "Westbound", "count": 25, "capacity": 40}]),
                Intersection(name="Indiranagar 100ft Road", city="Bengaluru", latitude=12.9784, longitude=77.6408, roads=4, demo=True, lane_data=[{"name": "Northbound", "count": 9, "capacity": 40}, {"name": "Eastbound", "count": 14, "capacity": 40}, {"name": "Southbound", "count": 8, "capacity": 40}, {"name": "Westbound", "count": 21, "capacity": 40}]),
                Intersection(name="Whitefield Main Road", city="Bengaluru", latitude=12.9698, longitude=77.7499, roads=3, demo=True, lane_data=[{"name": "Northbound", "count": 28, "capacity": 40}, {"name": "Eastbound", "count": 34, "capacity": 40}, {"name": "Southbound", "count": 22, "capacity": 40}]),
                Intersection(name="Jayanagar 4th Block", city="Bengaluru", latitude=12.9250, longitude=77.5838, roads=4, demo=True, lane_data=[{"name": "Northbound", "count": 10, "capacity": 40}, {"name": "Eastbound", "count": 13, "capacity": 40}, {"name": "Southbound", "count": 11, "capacity": 40}, {"name": "Westbound", "count": 15, "capacity": 40}]),
            ]
            db.add_all(demo)
            db.flush()
            db.add_all([
                Camera(name="MG Road north approach", camera_code="CAM-BLR-001", intersection_id=demo[0].id, source_type="upload", status="offline"),
                Camera(name="Brigade east approach", camera_code="CAM-BLR-002", intersection_id=demo[0].id, source_type="upload", status="offline"),
                Camera(name="Indiranagar junction", camera_code="CAM-BLR-003", intersection_id=demo[1].id, source_type="upload", status="offline"),
                Camera(name="Whitefield junction", camera_code="CAM-BLR-004", intersection_id=demo[2].id, source_type="upload", status="offline"),
            ])
            db.add_all([
                Alert(title="Demo density threshold reached", description="Whitefield Main Road crossed the configured demo density threshold.", severity="warning", intersection_name=demo[2].name, simulated=True),
                Alert(title="Camera offline", description="CAM-BLR-003 has no configured live source. Upload a recording or configure an authorized stream.", severity="info", intersection_name=demo[1].name, simulated=True),
            ])
        db.commit()
    finally:
        db.close()

