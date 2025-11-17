import numpy as np
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from backend.database import FusedTrack, CollisionRisk, Vessel
from config.settings import COLLISION_PARAMS
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CollisionDetector:
    def __init__(self, db_session: Session):
        self.db = db_session
        self.cpa_warning = COLLISION_PARAMS['cpa_warning_distance_meters']
        self.tcpa_warning = COLLISION_PARAMS['tcpa_warning_minutes']
        self.risk_levels = COLLISION_PARAMS['risk_levels']
    
    def calculate_cpa_tcpa(self, track_a, track_b):
        x1, y1 = track_a.longitude, track_a.latitude
        vx1, vy1 = track_a.velocity_x, track_a.velocity_y
        
        x2, y2 = track_b.longitude, track_b.latitude
        vx2, vy2 = track_b.velocity_x, track_b.velocity_y
        
        dvx = vx1 - vx2
        dvy = vy1 - vy2
        dx = x1 - x2
        dy = y1 - y2
        
        dv_squared = dvx**2 + dvy**2
        
        if dv_squared < 1e-6:
            current_distance = self.haversine_distance(y1, x1, y2, x2)
            return current_distance, float('inf')
        
        tcpa_seconds = -(dx * dvx + dy * dvy) / dv_squared
        
        if tcpa_seconds < 0:
            current_distance = self.haversine_distance(y1, x1, y2, x2)
            return current_distance, 0
        
        x1_cpa = x1 + vx1 * tcpa_seconds
        y1_cpa = y1 + vy1 * tcpa_seconds
        x2_cpa = x2 + vx2 * tcpa_seconds
        y2_cpa = y2 + vy2 * tcpa_seconds
        
        cpa_distance = self.haversine_distance(y1_cpa, x1_cpa, y2_cpa, x2_cpa)
        tcpa_minutes = tcpa_seconds / 60.0
        
        return cpa_distance, tcpa_minutes
    
    def haversine_distance(self, lat1, lon1, lat2, lon2):
        R = 6371000
        phi1, phi2 = np.radians(lat1), np.radians(lat2)
        dphi = np.radians(lat2 - lat1)
        dlambda = np.radians(lon2 - lon1)
        
        a = np.sin(dphi/2)**2 + np.cos(phi1) * np.cos(phi2) * np.sin(dlambda/2)**2
        c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1-a))
        
        return R * c
    
    def assess_risk_level(self, cpa_distance, tcpa_minutes):
        if cpa_distance < self.risk_levels['critical']['cpa'] and tcpa_minutes < self.risk_levels['critical']['tcpa']:
            return 'critical'
        elif cpa_distance < self.risk_levels['high']['cpa'] and tcpa_minutes < self.risk_levels['high']['tcpa']:
            return 'high'
        elif cpa_distance < self.risk_levels['medium']['cpa'] and tcpa_minutes < self.risk_levels['medium']['tcpa']:
            return 'medium'
        else:
            return 'low'
    
    def calculate_relative_bearing(self, track_a, track_b):
        dx = track_b.longitude - track_a.longitude
        dy = track_b.latitude - track_a.latitude
        
        bearing = np.degrees(np.arctan2(dx, dy)) % 360
        relative_bearing = (bearing - track_a.course_degrees) % 360
        
        return relative_bearing
    
    def generate_mitigation_advice(self, risk_level, relative_bearing, cpa_distance, tcpa_minutes):
        if risk_level == 'critical':
            action = "IMMEDIATE ACTION REQUIRED: "
            if relative_bearing < 180:
                action += "Alter course to starboard (right). "
            else:
                action += "Reduce speed and prepare for evasive maneuver. "
            action += f"CPA in {tcpa_minutes:.1f} minutes at {cpa_distance:.0f}m."
        elif risk_level == 'high':
            action = f"WARNING: Potential collision in {tcpa_minutes:.1f} minutes. Monitor closely and prepare to alter course."
        elif risk_level == 'medium':
            action = f"CAUTION: Vessel on converging course. CPA {cpa_distance:.0f}m in {tcpa_minutes:.1f} minutes."
        else:
            action = "Vessel detected, no immediate risk."
        
        return action
    
    def detect_collisions(self, time_window_start: datetime, time_window_end: datetime):
        logger.info(f"Detecting collisions for window {time_window_start} to {time_window_end}")
        
        tracks = self.db.query(FusedTrack).filter(
            FusedTrack.timestamp >= time_window_start,
            FusedTrack.timestamp <= time_window_end
        ).all()
        
        collision_risks = []
        
        for i, track_a in enumerate(tracks):
            for track_b in tracks[i+1:]:
                if track_a.vessel_id == track_b.vessel_id:
                    continue
                
                time_diff = abs((track_a.timestamp - track_b.timestamp).total_seconds())
                if time_diff > 60:
                    continue
                
                cpa_distance, tcpa_minutes = self.calculate_cpa_tcpa(track_a, track_b)
                
                if cpa_distance < self.cpa_warning and 0 < tcpa_minutes < self.tcpa_warning:
                    risk_level = self.assess_risk_level(cpa_distance, tcpa_minutes)
                    relative_bearing = self.calculate_relative_bearing(track_a, track_b)
                    mitigation = self.generate_mitigation_advice(risk_level, relative_bearing, cpa_distance, tcpa_minutes)
                    
                    closest_approach_time = track_a.timestamp + timedelta(minutes=tcpa_minutes)
                    
                    collision_risk = CollisionRisk(
                        track_id_a=track_a.track_id,
                        track_id_b=track_b.track_id,
                        timestamp=track_a.timestamp,
                        cpa_distance_meters=cpa_distance,
                        tcpa_minutes=tcpa_minutes,
                        risk_level=risk_level,
                        relative_bearing=relative_bearing,
                        closest_approach_time=closest_approach_time,
                        mitigation_suggested=mitigation
                    )
                    collision_risks.append(collision_risk)
        
        self.db.bulk_save_objects(collision_risks)
        self.db.commit()
        
        logger.info(f"Detected {len(collision_risks)} collision risks")
        return collision_risks