import pytest
from datetime import datetime, timedelta
from backend.database import SessionLocal, RawAISMessage, RadarContact, Vessel
from backend.fusion_engine import FusionEngine
from geoalchemy2.elements import WKTElement

@pytest.fixture
def db_session():
    session = SessionLocal()
    yield session
    session.close()

def test_haversine_distance(db_session):
    fusion_engine = FusionEngine(db_session)
    
    distance = fusion_engine.haversine_distance(1.3, 103.8, 1.31, 103.81)
    
    assert 1000 < distance < 2000

def test_association_same_location(db_session):
    fusion_engine = FusionEngine(db_session)
    
    vessel = Vessel(mmsi=123456789, name="Test", vessel_type="Container")
    db_session.add(vessel)
    db_session.commit()
    
    timestamp = datetime.now()
    point_wkt = "POINT(103.8 1.3)"
    
    ais_msg = RawAISMessage(
        mmsi=123456789,
        timestamp=timestamp,
        position=WKTElement(point_wkt, srid=4326),
        latitude=1.3,
        longitude=103.8,
        speed_knots=15,
        course_degrees=90,
        heading_degrees=90,
        nav_status='Under way',
        vessel_type='Container'
    )
    db_session.add(ais_msg)
    
    radar = RadarContact(
        sensor_id=1,
        timestamp=timestamp + timedelta(seconds=5),
        range_meters=1000,
        bearing_degrees=90,
        doppler_speed=7.5,
        position=WKTElement(point_wkt, srid=4326),
        confidence=0.9
    )
    db_session.add(radar)
    db_session.commit()
    
    clusters = fusion_engine.associate_detections([ais_msg], [radar], [])
    
    assert len(clusters) == 1
    assert len(clusters[0]) == 2

def test_fusion_weighted_average(db_session):
    fusion_engine = FusionEngine(db_session)
    
    cluster = [
        {'type': 'ais', 'lat': 1.3, 'lon': 103.8, 'weight': 0.9, 'timestamp': datetime.now(),
         'data': type('obj', (object,), {'mmsi': 123456789, 'speed_knots': 15, 'course_degrees': 90})()},
        {'type': 'radar', 'lat': 1.301, 'lon': 103.801, 'weight': 0.7, 'timestamp': datetime.now(),
         'data': type('obj', (object,), {'doppler_speed': 7.5})()}
    ]
    
    fused = fusion_engine.fuse_cluster(cluster)
    
    assert fused is not None
    assert 1.3 <= fused['latitude'] <= 1.301
    assert 103.8 <= fused['longitude'] <= 103.801