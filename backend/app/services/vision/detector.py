from pathlib import Path
import time

from app.core.config import settings
from app.database import SessionLocal
from app.models.entities import DetectionRun


def count_unique_track_ids(track_ids: list[int]) -> int:
    """Count tracked objects once even when they occur in many sampled frames."""
    return len(set(track_ids))


def process_detection(run_id: int) -> None:
    db = SessionLocal()
    run = db.get(DetectionRun, run_id)
    if run is None:
        db.close()
        return
    try:
        if not Path(settings.yolo_model_path).exists():
            run.status = "unavailable"
            run.error = "YOLO weights are missing. Add a compatible model file and retry."
            db.commit()
            return
        try:
            from ultralytics import YOLO
        except ImportError:
            run.status = "unavailable"
            run.error = "Install backend/requirements-vision.txt to enable YOLO inference."
            db.commit()
            return
        run.status = "processing"
        db.commit()
        model = YOLO(settings.yolo_model_path)
        started = time.perf_counter()
        class_names = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck", 1: "bicycle"}
        unique: dict[str, set[int]] = {name: set() for name in class_names.values()}
        result_stream = model.track(source=run.stored_path, tracker="bytetrack.yaml", stream=True, persist=True, verbose=False)
        for result in result_stream:
            if result.boxes is None or result.boxes.id is None:
                continue
            ids = result.boxes.id.int().cpu().tolist()
            classes = result.boxes.cls.int().cpu().tolist()
            for track_id, class_id in zip(ids, classes):
                label = class_names.get(class_id)
                if label:
                    unique[label].add(track_id)
        elapsed = max(time.perf_counter() - started, 0.001)
        run.counts = {key: len(value) for key, value in unique.items()}
        run.total_vehicles = sum(run.counts.values())
        run.fps = round(run.total_vehicles / elapsed, 2)
        run.status = "completed"
        db.commit()
    except Exception as exc:
        run.status = "failed"
        run.error = f"Video processing failed: {type(exc).__name__}"
        db.commit()
    finally:
        db.close()

