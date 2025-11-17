import logging
from datetime import datetime, timedelta
from backend.database import SessionLocal, init_db, Sensor, User, FusedTrack
from backend.ais_ingestion import AISIngestion
from backend.radar_processor import RadarProcessor
from backend.satellite_handler import SatelliteHandler
from backend.fusion_engine import FusionEngine
from backend.tracking import VesselTracker
from backend.collision_detector import CollisionDetector
from frontend.map_visualizer import MaritimeMapVisualizer
from frontend.dashboard import MaritimeDashboard
from config.settings import DATA_DIR, MARITIME_TRAFFIC_FILE
import subprocess
import json

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def setup_sensors(db_session):
    logger.info("Setting up sensors")
    
    sensors = [
        Sensor(
            sensor_id=1,
            sensor_type='radar',
            name='Meridian Strait Radar Station',
            latitude=1.30,
            longitude=103.80,
            coverage_radius_meters=50000,
            metadata_json=json.dumps({'frequency': '9.4 GHz', 'power': '25 kW'})
        ),
        Sensor(
            sensor_id=2,
            sensor_type='satellite',
            name='MaritimeSat-1',
            latitude=1.35,
            longitude=103.85,
            coverage_radius_meters=200000,
            metadata_json=json.dumps({'orbit': 'LEO', 'resolution': '3m'})
        ),
        Sensor(
            sensor_id=3,
            sensor_type='ais_station',
            name='Meridian AIS Base Station',
            latitude=1.28,
            longitude=103.78,
            coverage_radius_meters=75000,
            metadata_json=json.dumps({'channels': ['A', 'B']})
        )
    ]
    
    for sensor in sensors:
        db_session.merge(sensor)
    
    default_user = User(
        user_id=1,
        username='system_admin',
        email='admin@maritime-tracking.com',
        role='administrator'
    )
    db_session.merge(default_user)
    
    db_session.commit()
    logger.info("Sensors and users initialized")

def main():
    logger.info("=== Maritime Vessel Tracking Pipeline Started ===")
    
    logger.info("Step 1: Generating synthetic dataset")
    try:
        subprocess.run(['python', 'data/generate_synthetic_ais.py'], check=True)
    except Exception as e:
        logger.error(f"Dataset generation failed: {e}")
        return
    
    logger.info("Step 2: Initializing SQLite database")
    init_db()
    
    db_session = SessionLocal()
    
    try:
        logger.info("Step 3: Setting up sensors")
        setup_sensors(db_session)
        
        logger.info("Step 4: Loading vessel registry and AIS data")
        ais_loader = AISIngestion(db_session)
        ais_loader.load_vessel_registry(DATA_DIR / 'vessel_registry.csv')
        ais_loader.load_ais_messages(MARITIME_TRAFFIC_FILE)
        
        logger.info("Step 5: Generating synthetic radar and satellite data")
        start_time = datetime(2024, 11, 15, 8, 0, 0)
        end_time = datetime(2024, 11, 15, 10, 0, 0)
        
        ais_messages = ais_loader.get_messages_by_time_range(start_time, end_time)
        
        radar_processor = RadarProcessor(db_session)
        radar_processor.generate_synthetic_radar_contacts(ais_messages, radar_sensor_id=1)
        
        satellite_handler = SatelliteHandler(db_session)
        satellite_handler.generate_synthetic_satellite_observations(ais_messages, satellite_sensor_id=2)
        
        logger.info("Step 6: Running fusion engine")
        fusion_engine = FusionEngine(db_session)
        
        current_time = start_time
        window_duration = timedelta(minutes=10)
        
        while current_time < end_time:
            window_end = current_time + window_duration
            fusion_engine.process_time_window(current_time, window_end)
            current_time = window_end
        
        logger.info("Step 7: Running tracking algorithm")
        tracker = VesselTracker(db_session)
        
        all_tracks = db_session.query(FusedTrack).order_by(FusedTrack.timestamp).all()
        tracker.update_tracks(all_tracks)
        
        logger.info("Step 8: Detecting collision risks")
        collision_detector = CollisionDetector(db_session)
        collision_detector.detect_collisions(start_time, end_time)
        
        logger.info("Step 9: Generating visualizations")
        map_viz = MaritimeMapVisualizer(db_session)
        map_viz.generate_map(start_time, end_time, 'maritime_map.html')
        
        dashboard = MaritimeDashboard(db_session)
        dashboard.plot_traffic_heatmap(start_time, end_time, 'traffic_heatmap.png')
        dashboard.plot_collision_risk_timeline(start_time, end_time, 'collision_timeline.png')
        dashboard.plot_vessel_type_distribution('vessel_types.png')
        
        logger.info("=== Pipeline Completed Successfully ===")
        logger.info("Generated files:")
        logger.info("  - maritime_map.html (Interactive vessel tracking map)")
        logger.info("  - traffic_heatmap.png (Traffic density visualization)")
        logger.info("  - collision_timeline.png (Collision risk timeline)")
        logger.info("  - vessel_types.png (Fleet composition)")
        logger.info("  - maritime_tracking.db (SQLite database with all data)")
        
    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
    finally:
        db_session.close()

if __name__ == '__main__':
    main()