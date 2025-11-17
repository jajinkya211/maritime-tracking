import numpy as np
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from backend.database import SatelliteObservation, Sensor, Vessel
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SatelliteHandler:
    def __init__(self, db_session: Session):
        self.db = db_session
    
    def generate_synthetic_satellite_observations(self, ais_messages, satellite_sensor_id: int):
        logger.info(f"Generating synthetic satellite observations for sensor {satellite_sensor_id}")
        
        observations = []
        sampled_messages = [msg for msg in ais_messages if np.random.random() < 0.1]
        
        for msg in sampled_messages:
            noisy_lat = msg.latitude + np.random.normal(0, 0.0003)
            noisy_lon = msg.longitude + np.random.normal(0, 0.0003)
            
            vessel = self.db.query(Vessel).filter(Vessel.mmsi == msg.mmsi).first()
            vessel_length = vessel.length_meters if vessel else 150
            length_estimate = vessel_length + np.random.normal(0, 10)
            
            obs = SatelliteObservation(
                sensor_id=satellite_sensor_id,
                timestamp=msg.timestamp + timedelta(minutes=np.random.randint(-30, 30)),
                latitude=noisy_lat,
                longitude=noisy_lon,
                vessel_length_estimate=length_estimate,
                image_quality=np.random.uniform(0.5, 0.95)
            )
            observations.append(obs)
        
        self.db.bulk_save_objects(observations)
        self.db.commit()
        
        logger.info(f"Generated {len(observations)} satellite observations")
        return observations
    
    def get_observations_by_time_range(self, start_time: datetime, end_time: datetime):
        return self.db.query(SatelliteObservation).filter(
            SatelliteObservation.timestamp >= start_time,
            SatelliteObservation.timestamp <= end_time
        ).all()