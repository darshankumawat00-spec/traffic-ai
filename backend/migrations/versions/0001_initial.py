"""Create core traffic intelligence tables."""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("users", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("email", sa.String(255), nullable=False), sa.Column("name", sa.String(120), nullable=False), sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("role", sa.String(32), nullable=False), sa.Column("is_active", sa.Boolean(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table("intersections", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(150), nullable=False), sa.Column("city", sa.String(100), nullable=False), sa.Column("latitude", sa.Float(), nullable=False), sa.Column("longitude", sa.Float(), nullable=False), sa.Column("roads", sa.Integer(), nullable=False), sa.Column("lane_data", sa.JSON(), nullable=False), sa.Column("monitoring", sa.Boolean(), nullable=False), sa.Column("demo", sa.Boolean(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_intersections_name", "intersections", ["name"])
    op.create_index("ix_intersections_city", "intersections", ["city"])
    op.create_table("cameras", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(150), nullable=False), sa.Column("camera_code", sa.String(64), nullable=False), sa.Column("intersection_id", sa.Integer(), sa.ForeignKey("intersections.id", ondelete="SET NULL")), sa.Column("source_type", sa.String(24), nullable=False), sa.Column("stream_url", sa.Text()), sa.Column("secret_encrypted", sa.Text()), sa.Column("status", sa.String(24), nullable=False), sa.Column("enabled", sa.Boolean(), nullable=False), sa.Column("last_connected", sa.DateTime(timezone=True)))
    op.create_index("ix_cameras_camera_code", "cameras", ["camera_code"], unique=True)
    op.create_table("alerts", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("title", sa.String(160), nullable=False), sa.Column("description", sa.Text(), nullable=False), sa.Column("severity", sa.String(20), nullable=False), sa.Column("status", sa.String(20), nullable=False), sa.Column("intersection_name", sa.String(150)), sa.Column("simulated", sa.Boolean(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("detection_runs", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("filename", sa.String(255), nullable=False), sa.Column("stored_path", sa.Text(), nullable=False), sa.Column("status", sa.String(24), nullable=False), sa.Column("total_vehicles", sa.Integer(), nullable=False), sa.Column("counts", sa.JSON(), nullable=False), sa.Column("fps", sa.Float(), nullable=False), sa.Column("error", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("simulation_records", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("intersection_name", sa.String(150), nullable=False), sa.Column("input_data", sa.JSON(), nullable=False), sa.Column("recommendation", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))

def downgrade():
    op.drop_table("simulation_records")
    op.drop_table("detection_runs")
    op.drop_table("alerts")
    op.drop_index("ix_cameras_camera_code", table_name="cameras")
    op.drop_table("cameras")
    op.drop_index("ix_intersections_city", table_name="intersections")
    op.drop_index("ix_intersections_name", table_name="intersections")
    op.drop_table("intersections")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
