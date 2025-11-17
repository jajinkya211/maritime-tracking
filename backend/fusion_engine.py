import numpy as np
from scipy.optimize import linear_sum_assignment
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from backend.database import RawAISMessage, RadarContact, SatelliteObservation, FusedTrack, TimeWindow, Vessel
from config.settings import FUSION_PARAMS
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FusionEngine:
    def __init__(self, db_session: Session):
        self.db = db_session
        self.association_threshold = FUSION_PARAMS['association_threshold_meters']
        self.time_window = FUSION_PARAMS['time_sync_window_seconds']
        self.weights = FUSION_PARAMS['confidence_weights']
    
    def haversine_distance(self, lat1, lon1, lat2, lon2):
        R = 6371000
        phi1, phi2 = np.radians(lat1), np.radians(lat2)
        dphi = np.radians(lat2 - lat1)
        dlambda = np.radians(lon2 - lon1)
        
        a = np.sin(dphi/2)**2 + np.cos(phi1) * np.cos(phi2) * np.sin(dlambda/2)**2
        c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1-a))
        
        return R * c
    
    def associate_detections(self, ais_detections, radar_detections, satellite_detections):
        all_detections = []
        
        for ais in ais_detections:
            all_detections.append({
                'type': 'ais',
                'data': ais,
                'lat': ais.latitude,
                'lon': ais.longitude,
                'timestamp': ais.timestamp,
                'weight': self.weights['ais']
            })
        
        for radar in radar_detections:
            all_detections.append({
                'type': 'radar',
                'data': radar,
                'lat': radar.latitude,
                'lon': radar.longitude,
                'timestamp': radar.timestamp,
                'weight': self.weights['radar'] * radar.confidence
            })
        
        for sat in satellite_detections:
            all_detections.append({
                'type': 'satellite',
                'data': sat,
                'lat': sat.latitude,
                'lon': sat.longitude,
                'timestamp': sat.timestamp,
                'weight': self.weights['satellite'] * sat.image_quality
            })
        
        if len(all_detections) == 0:
            return []
        
        clusters = []
        used = set()
        
        for i, det1 in enumerate(all_detections):
            if i in used:
                continue
            
            cluster = [det1]
            used.add(i)
            
            for j, det2 in enumerate(all_detections):
                if j in used or j <= i:
                    continue
                
                dist = self.haversine_distance(det1['lat'], det1['lon'], det2['lat'], det2['lon'])
                time_diff = abs((det1['timestamp'] - det2['timestamp']).total_seconds())
                
                if dist < self.association_threshold and time_diff < self.time_window:
                    cluster.append(det2)
                    used.add(j)
            
            clusters.append(cluster)
        
        return clusters
    
    def fuse_cluster(self, cluster):
        total_weight = sum(det['weight'] for det in cluster)
        
        if total_weight == 0:
            return None
        
        fused_lat = sum(det['lat'] * det['weight'] for det in cluster) / total_weight
        fused_lon = sum(det['lon'] * det['weight'] for det in cluster) / total_weight
        
        timestamps = [det['timestamp'] for det in cluster]
        fused_timestamp = min(timestamps) + (max(timestamps) - min(timestamps)) / 2
        
        ais_detections = [det for det in cluster if det['type'] == 'ais']
        
        mmsi = None
        vessel_id = None
        speed_knots = 0
        course_degrees = 0
        
        if ais_detections:
            ais_data = ais_detections[0]['data']
            mmsi = ais_data.mmsi
            vessel = self.db.query(Vessel).filter(Vessel.mmsi == mmsi).first()
            vessel_id = vessel.vessel_id if vessel else None
            speed_knots = ais_data.speed_knots
            course_degrees = ais_data.course_degrees
        else:
            radar_detections = [det for det in cluster if det['type'] == 'radar']
            if radar_detections:
                speed_knots = abs(radar_detections[0]['data'].doppler_speed) / 0.514444
        
        velocity_x = speed_knots * 0.514444 * np.sin(np.radians(course_degrees))
        velocity_y = speed_knots * 0.514444 * np.cos(np.radians(course_degrees))
        
        sensor_sources = [{'type': det['type'], 'weight': det['weight']} for det in cluster]
        
        return {
            'latitude': fused_lat,
            'longitude': fused_lon,
            'timestamp': fused_timestamp,
            'vessel_id': vessel_id,
            'speed_knots': speed_knots,
            'course_degrees': course_degrees,
            'velocity_x': velocity_x,
            'velocity_y': velocity_y,
            'sensor_sources': sensor_sources
        }
    
    def process_time_window(self, start_time: datetime, end_time: datetime):
        logger.info(f"Processing fusion for time window {start_time} to {end_time}")
        
        time_window = TimeWindow(
            start_time=start_time,
            end_time=end_time,
            duration_seconds=(end_time - start_time).total_seconds()
        )
        self.db.add(time_window)
        self.db.flush()
        
        ais_msgs = self.db.query(RawAISMessage).filter(
            RawAISMessage.timestamp >= start_time,
            RawAISMessage.timestamp <= end_time
        ).all()
        
        radar_contacts = self.db.query(RadarContact).filter(
            RadarContact.timestamp >= start_time,
            RadarContact.timestamp <= end_time
        ).all()
        
        sat_obs = self.db.query(SatelliteObservation).filter(
            SatelliteObservation.timestamp >= start_time,
            SatelliteObservation.timestamp <= end_time
        ).all()
        
        logger.info(f"Found {len(ais_msgs)} AIS, {len(radar_contacts)} radar, {len(sat_obs)} satellite detections")
        
        clusters = self.associate_detections(ais_msgs, radar_contacts, sat_obs)
        logger.info(f"Associated into {len(clusters)} clusters")
        
        fused_tracks = []
        for cluster in clusters:
            fused_data = self.fuse_cluster(cluster)
            if fused_data:
                track = FusedTrack(
                    window_id=time_window.window_id,
                    vessel_id=fused_data['vessel_id'],
                    timestamp=fused_data['timestamp'],
                    latitude=fused_data['latitude'],
                    longitude=fused_data['longitude'],
                    velocity_x=fused_data['velocity_x'],
                    velocity_y=fused_data['velocity_y'],
                    speed_knots=fused_data['speed_knots'],
                    course_degrees=fused_data['course_degrees'],
                    state_vector_json=json.dumps({
                        'x': fused_data['longitude'],
                        'y': fused_data['latitude'],
                        'vx': fused_data['velocity_x'],
                        'vy': fused_data['velocity_y']
                    }),
                    fusion_method='weighted_average',
                    sensor_sources_json=json.dumps(fused_data['sensor_sources'])
                )
                fused_tracks.append(track)
        
        self.db.bulk_save_objects(fused_tracks)
        self.db.commit()
        
        logger.info(f"Created {len(fused_tracks)} fused tracks")
        return fused_tracks