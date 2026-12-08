from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from urllib.parse import urlparse


class UserOut(BaseModel):
    id: int
    email: EmailStr
    name: str
    role: str
    model_config = ConfigDict(from_attributes=True)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class RegisterIn(LoginIn):
    name: str = Field(min_length=2, max_length=120)


class IntersectionIn(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    city: str = Field(min_length=2, max_length=100)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    roads: int = Field(default=4, ge=2, le=12)
    monitoring: bool = True
    lane_data: list = Field(default_factory=list)


class CameraIn(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    camera_code: str = Field(min_length=2, max_length=64)
    intersection_id: int | None = None
    source_type: str = "upload"
    stream_url: str | None = None
    credential: str | None = None
    enabled: bool = True

    @field_validator("stream_url")
    @classmethod
    def keep_credentials_out_of_url(cls, value: str | None):
        if value:
            parsed = urlparse(value)
            if parsed.username or parsed.password:
                raise ValueError("Keep credentials in the encrypted credential field, not inside the stream URL.")
            if parsed.scheme not in {"rtsp", "rtsps", "http", "https"}:
                raise ValueError("Stream URL must use RTSP, RTSPS, HTTP or HTTPS.")
        return value


class LaneDemand(BaseModel):
    lane: str
    vehicle_count: int = Field(ge=0)
    capacity: int = Field(gt=0)
    phase: str


class RecommendationIn(BaseModel):
    intersection_name: str = "Simulation intersection"
    lanes: list[LaneDemand] = Field(min_length=1)
    min_green: int = Field(default=10, ge=5, le=60)
    max_green: int = Field(default=60, ge=15, le=120)
    cycle_seconds: int = Field(default=120, ge=40, le=240)
    yellow_seconds: int = Field(default=3, ge=3, le=8)
    all_red_seconds: int = Field(default=1, ge=1, le=5)


class EmergencyRequest(BaseModel):
    intersection_id: int
    vehicle_type: str = Field(pattern="^(ambulance|fire|police)$")
    route: list[str] = Field(min_length=1, max_length=12)

