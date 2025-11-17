import numpy as np
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from backend.database import RadarContact, Sensor
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RadarProcessor:
    def __init__(self, db_session: Session):
        self.db = db_session
    
    def generate_synthetic_radar_contacts(self, ais_messages, radar_sensor_id: int):
        logger.info(f"Generating synthetic radar contacts for sensor {radar_sensor_id}")
        
        radar_contacts = []
        radar_lat = 1.30
        radar_lon = 103.80
        
        for msg in ais_messages:
            if np.random.random() > 0.7:
                lat_diff = msg.latitude - radar_lat
                lon_diff = msg.longitude - radar_lon
                
                range_meters = np.sqrt((lat_diff * 111320)**2 + (lon_diff * 111320 * np.cos(np.radians(radar_lat)))**2)
                
                if range_meters > 50000:
                    continue
                
                bearing = np.degrees(np.arctan2(lon_diff, lat_diff)) % 360
                
                range_noise = np.random.normal(0, 20)
                bearing_noise = np.random.normal(0, 2)
                
                range_meters += range_noise
                bearing = (bearing + bearing_noise) % 360
                
                doppler_speed = msg.speed_knots * 0.514444 * np.cos(np.radians(bearing - msg.course_degrees))
                
                noisy_lat = msg.latitude + np.random.normal(0, 0.0002)
                noisy_lon = msg.longitude + np.random.normal(0, 0.0002)
                
                contact = RadarContact(
                    sensor_id=radar_sensor_id,
                    timestamp=msg.timestamp + timedelta(seconds=np.random.randint(-5, 5)),
                    range_meters=range_meters,
                    bearing_degrees=bearing,
                    doppler_speed=doppler_speed,
                    latitude=noisy_lat,
                    longitude=noisy_lon,
                    confidence=np.random.uniform(0.6, 0.9)
                )
                radar_contacts.append(contact)
        
        self.db.bulk_save_objects(radar_contacts)
        self.db.commit()
        
        logger.info(f"Generated {len(radar_contacts)} radar contacts")
        return radar_contacts
    
    def get_contacts_by_time_range(self, start_time: datetime, end_time: datetime):
        return self.db.query(RadarContact).filter(
            RadarContact.timestamp >= start_time,
            RadarContact.timestamp <= end_time
        ).all()