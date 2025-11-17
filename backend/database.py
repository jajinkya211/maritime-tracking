from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, BigInteger, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from config.settings import DATABASE_URL

Base = declarative_base()

class MaritimeZone(Base):
    __tablename__ = 'maritime_zones'
    zone_id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class Sensor(Base):
    __tablename__ = 'sensors'
    sensor_id = Column(Integer, primary_key=True)
    sensor_type = Column(String(50), nullable=False)
    name = Column(String(255))
    latitude = Column(Float)
    longitude = Column(Float)
    coverage_radius_meters = Column(Float)
    status = Column(String(50), default='active')
    metadata_json = Column(Text)

class TimeWindow(Base):
    __tablename__ = 'time_windows'
    window_id = Column(Integer, primary_key=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    duration_seconds = Column(Float)

class Vessel(Base):
    __tablename__ = 'vessels'
    vessel_id = Column(Integer, primary_key=True)
    mmsi = Column(BigInteger, unique=True, nullable=False)
    name = Column(String(255))
    imo = Column(String(20))
    vessel_type = Column(String(100))
    length_meters = Column(Float)
    beam_meters = Column(Float)
    draft_meters = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

class RawAISMessage(Base):
    __tablename__ = 'raw_ais_messages'
    msg_id = Column(Integer, primary_key=True)
    mmsi = Column(BigInteger, ForeignKey('vessels.mmsi'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    latitude = Column(Float)
    longitude = Column(Float)
    speed_knots = Column(Float)
    course_degrees = Column(Float)
    heading_degrees = Column(Float)
    nav_status = Column(String(50))
    vessel_type = Column(String(100))

class RadarContact(Base):
    __tablename__ = 'radar_contacts'
    contact_id = Column(Integer, primary_key=True)
    sensor_id = Column(Integer, ForeignKey('sensors.sensor_id'))
    timestamp = Column(DateTime, nullable=False)
    range_meters = Column(Float)
    bearing_degrees = Column(Float)
    doppler_speed = Column(Float)
    latitude = Column(Float)
    longitude = Column(Float)
    confidence = Column(Float)

class SatelliteObservation(Base):
    __tablename__ = 'satellite_observations'
    obs_id = Column(Integer, primary_key=True)
    sensor_id = Column(Integer, ForeignKey('sensors.sensor_id'))
    timestamp = Column(DateTime, nullable=False)
    latitude = Column(Float)
    longitude = Column(Float)
    vessel_length_estimate = Column(Float)
    image_quality = Column(Float)

class FusedTrack(Base):
    __tablename__ = 'fused_tracks'
    track_id = Column(Integer, primary_key=True)
    window_id = Column(Integer, ForeignKey('time_windows.window_id'))
    vessel_id = Column(Integer, ForeignKey('vessels.vessel_id'))
    timestamp = Column(DateTime, nullable=False)
    latitude = Column(Float)
    longitude = Column(Float)
    velocity_x = Column(Float)
    velocity_y = Column(Float)
    speed_knots = Column(Float)
    course_degrees = Column(Float)
    state_vector_json = Column(Text)
    covariance_matrix_json = Column(Text)
    fusion_method = Column(String(50))
    sensor_sources_json = Column(Text)

class CollisionRisk(Base):
    __tablename__ = 'collision_risks'
    risk_id = Column(Integer, primary_key=True)
    track_id_a = Column(Integer, ForeignKey('fused_tracks.track_id'), nullable=False)
    track_id_b = Column(Integer, ForeignKey('fused_tracks.track_id'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    cpa_distance_meters = Column(Float)
    tcpa_minutes = Column(Float)
    risk_level = Column(String(20))
    relative_bearing = Column(Float)
    closest_approach_time = Column(DateTime)
    mitigation_suggested = Column(Text)

class User(Base):
    __tablename__ = 'users'
    user_id = Column(Integer, primary_key=True)
    username = Column(String(100), unique=True, nullable=False)
    email = Column(String(255))
    role = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)

class TrackAnnotation(Base):
    __tablename__ = 'track_annotations'
    annotation_id = Column(Integer, primary_key=True)
    track_id = Column(Integer, ForeignKey('fused_tracks.track_id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.user_id'), nullable=False)
    content = Column(Text)
    annotation_type = Column(String(50))
    timestamp = Column(DateTime, default=datetime.utcnow)

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    Base.metadata.create_all(bind=engine)