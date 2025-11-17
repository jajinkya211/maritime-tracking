import pytest
import numpy as np
from datetime import datetime
from backend.tracking import VesselTracker
from backend.database import SessionLocal

@pytest.fixture
def db_session():
    session = SessionLocal()
    yield session
    session.close()

def test_kalman_filter_creation(db_session):
    tracker = VesselTracker(db_session)
    
    initial_state = {
        'longitude': 103.8,
        'latitude': 1.3,
        'velocity_x': 0.001,
        'velocity_y': 0.001
    }
    
    kf = tracker.create_kalman_filter(initial_state)
    
    assert kf.x[0] == 103.8
    assert kf.x[1] == 1.3
    assert kf.dim_x == 4
    assert kf.dim_z == 2

def test_kalman_filter_prediction(db_session):
    tracker = VesselTracker(db_session)
    
    initial_state = {
        'longitude': 103.8,
        'latitude': 1.3,
        'velocity_x': 0.001,
        'velocity_y': 0.001
    }
    
    kf = tracker.create_kalman_filter(initial_state)
    
    kf.predict()
    
    assert kf.x[0] > 103.8
    assert kf.x[1] > 1.3