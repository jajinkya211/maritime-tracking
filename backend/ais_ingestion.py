import pandas as pd
from datetime import datetime
from sqlalchemy.orm import Session
from backend.database import Vessel, RawAISMessage
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AISIngestion:
    def __init__(self, db_session: Session):
        self.db = db_session
    
    def load_vessel_registry(self, registry_file: str):
        logger.info(f"Loading vessel registry from {registry_file}")
        df = pd.read_csv(registry_file)
        
        for _, row in df.iterrows():
            vessel = Vessel(
                vessel_id=int(row['vessel_id']),
                mmsi=int(row['mmsi']),
                name=row['name'],
                imo=row['imo'],
                vessel_type=row['vessel_type'],
                length_meters=float(row['length_meters']),
                beam_meters=float(row['beam_meters']),
                draft_meters=float(row['draft_meters'])
            )
            self.db.merge(vessel)
        
        self.db.commit()
        logger.info(f"Loaded {len(df)} vessels into database")
    
    def load_ais_messages(self, ais_file: str):
        logger.info(f"Loading AIS messages from {ais_file}")
        df = pd.read_csv(ais_file)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        batch_size = 1000
        total_loaded = 0
        
        for i in range(0, len(df), batch_size):
            batch = df.iloc[i:i+batch_size]
            
            for _, row in batch.iterrows():
                ais_msg = RawAISMessage(
                    mmsi=int(row['mmsi']),
                    timestamp=row['timestamp'],
                    latitude=float(row['latitude']),
                    longitude=float(row['longitude']),
                    speed_knots=float(row['speed_knots']),
                    course_degrees=float(row['course_degrees']),
                    heading_degrees=float(row['heading_degrees']),
                    nav_status=row['nav_status'],
                    vessel_type=row['vessel_type']
                )
                self.db.add(ais_msg)
            
            self.db.commit()
            total_loaded += len(batch)
            logger.info(f"Loaded {total_loaded}/{len(df)} AIS messages")
        
        logger.info(f"Completed loading {total_loaded} AIS messages")
        return total_loaded
    
    def get_messages_by_time_range(self, start_time: datetime, end_time: datetime):
        return self.db.query(RawAISMessage).filter(
            RawAISMessage.timestamp >= start_time,
            RawAISMessage.timestamp <= end_time
        ).all()
    
    def get_messages_by_vessel(self, mmsi: int):
        return self.db.query(RawAISMessage).filter(
            RawAISMessage.mmsi == mmsi
        ).order_by(RawAISMessage.timestamp).all()