import pytest
from datetime import datetime
from backend.collision_detector import CollisionDetector
from backend.database import SessionLocal, FusedTrack
from geoalchemy2.elements import WKTElement

@pytest.fixture
def db_session():
    session = SessionLocal()
    yield session
    session.close()

def test_cpa_calculation_converging(db_session):
    detector = CollisionDetector(db_session)
    
    track_a = type('obj', (object,), {
        'longitude': 103.8,
        'latitude': 1.3,
        'velocity_x': 0.001,
        'velocity_y': 0,
        'course_degrees': 90
    })()
    
    track_b = type('obj', (object,), {
        'longitude': 103.81,
        'latitude': 1.301,
        'velocity_x': -0.001,
        'velocity_y': 0,
        'course_degrees': 270
    })()
    
    cpa_distance, tcpa_minutes = detector.calculate_cpa_tcpa(track_a, track_b)
    
    assert cpa_distance < 500
    assert tcpa_minutes > 0

def test_risk_level_assessment(db_session):
    detector = CollisionDetector(db_session)
    
    risk = detector.assess_risk_level(400, 4)
    assert risk == 'critical'
    
    risk = detector.assess_risk_level(800, 8)
    assert risk == 'high'
    
    risk = detector.assess_risk_level(1500, 12)
    assert risk == 'medium'