import numpy as np
from filterpy.kalman import KalmanFilter
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from backend.database import FusedTrack
from config.settings import TRACKING_PARAMS
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VesselTracker:
    def __init__(self, db_session: Session):
        self.db = db_session
        self.active_tracks = {}
        self.process_noise = TRACKING_PARAMS['process_noise']
        self.measurement_noise = TRACKING_PARAMS['measurement_noise_ais']
    
    def create_kalman_filter(self, initial_state):
        kf = KalmanFilter(dim_x=4, dim_z=2)
        
        kf.x = np.array([
            initial_state['longitude'],
            initial_state['latitude'],
            initial_state['velocity_x'],
            initial_state['velocity_y']
        ])
        
        dt = 1.0
        kf.F = np.array([
            [1, 0, dt, 0],
            [0, 1, 0, dt],
            [0, 0, 1, 0],
            [0, 0, 0, 1]
        ])
        
        kf.H = np.array([
            [1, 0, 0, 0],
            [0, 1, 0, 0]
        ])
        
        kf.P *= 100
        kf.R = np.eye(2) * self.measurement_noise
        kf.Q = np.eye(4) * self.process_noise
        
        return kf
    
    def update_tracks(self, fused_tracks):
        logger.info(f"Updating {len(fused_tracks)} tracks with Kalman filter")
        
        updated_tracks = []
        
        for track in fused_tracks:
            vessel_id = track.vessel_id
            
            if vessel_id not in self.active_tracks:
                initial_state = {
                    'longitude': track.longitude,
                    'latitude': track.latitude,
                    'velocity_x': track.velocity_x,
                    'velocity_y': track.velocity_y
                }
                kf = self.create_kalman_filter(initial_state)
                self.active_tracks[vessel_id] = {
                    'filter': kf,
                    'last_update': track.timestamp,
                    'track_id': track.track_id
                }
            else:
                kf = self.active_tracks[vessel_id]['filter']
                last_time = self.active_tracks[vessel_id]['last_update']
                dt = (track.timestamp - last_time).total_seconds()
                
                if dt > 0:
                    kf.F[0, 2] = dt
                    kf.F[1, 3] = dt
                    kf.predict()
                
                measurement = np.array([track.longitude, track.latitude])
                kf.update(measurement)
                
                self.active_tracks[vessel_id]['last_update'] = track.timestamp
            
            smoothed_state = kf.x
            covariance = kf.P
            
            track.state_vector_json = json.dumps({
                'x': float(smoothed_state[0]),
                'y': float(smoothed_state[1]),
                'vx': float(smoothed_state[2]),
                'vy': float(smoothed_state[3])
            })
            track.covariance_matrix_json = json.dumps({
                'P': covariance.tolist()
            })
            
            track.longitude = float(smoothed_state[0])
            track.latitude = float(smoothed_state[1])
            track.velocity_x = float(smoothed_state[2])
            track.velocity_y = float(smoothed_state[3])
            
            speed_ms = np.sqrt(smoothed_state[2]**2 + smoothed_state[3]**2)
            track.speed_knots = speed_ms / 0.514444
            track.course_degrees = np.degrees(np.arctan2(smoothed_state[2], smoothed_state[3])) % 360
            
            updated_tracks.append(track)
        
        self.db.commit()
        logger.info(f"Updated {len(updated_tracks)} tracks")
        
        return updated_tracks
    
    def get_vessel_trajectory(self, vessel_id: int):
        tracks = self.db.query(FusedTrack).filter(
            FusedTrack.vessel_id == vessel_id
        ).order_by(FusedTrack.timestamp).all()
        
        return tracks