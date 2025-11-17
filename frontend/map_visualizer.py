import folium
from folium import plugins
from sqlalchemy.orm import Session
from backend.database import FusedTrack, CollisionRisk, Vessel
from datetime import datetime
from config.settings import VISUALIZATION_PARAMS
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MaritimeMapVisualizer:
    def __init__(self, db_session: Session):
        self.db = db_session
        self.map_center = VISUALIZATION_PARAMS['map_center']
        self.map_zoom = VISUALIZATION_PARAMS['map_zoom']
        self.color_map = VISUALIZATION_PARAMS['track_color_by_type']
    
    def create_base_map(self):
        m = folium.Map(
            location=self.map_center,
            zoom_start=self.map_zoom,
            tiles='OpenStreetMap'
        )
        return m
    
    def add_vessel_tracks(self, m, start_time: datetime, end_time: datetime):
        tracks = self.db.query(FusedTrack).filter(
            FusedTrack.timestamp >= start_time,
            FusedTrack.timestamp <= end_time
        ).all()
        
        vessel_trajectories = {}
        for track in tracks:
            if track.vessel_id not in vessel_trajectories:
                vessel_trajectories[track.vessel_id] = []
            vessel_trajectories[track.vessel_id].append(track)
        
        for vessel_id, trajectory in vessel_trajectories.items():
            trajectory.sort(key=lambda x: x.timestamp)
            
            vessel = self.db.query(Vessel).filter(Vessel.vessel_id == vessel_id).first()
            vessel_type = vessel.vessel_type if vessel else 'Unknown'
            vessel_name = vessel.name if vessel else f"Vessel {vessel_id}"
            
            color = self.color_map.get(vessel_type, 'gray')
            
            points = [(track.latitude, track.longitude) for track in trajectory]
            
            if points:
                folium.PolyLine(
                    points,
                    color=color,
                    weight=2,
                    opacity=0.7,
                    popup=f"{vessel_name} ({vessel_type})"
                ).add_to(m)
                
                last_track = trajectory[-1]
                folium.CircleMarker(
                    location=[last_track.latitude, last_track.longitude],
                    radius=5,
                    color=color,
                    fill=True,
                    fillColor=color,
                    fillOpacity=0.8,
                    popup=f"""
                        <b>{vessel_name}</b><br>
                        Type: {vessel_type}<br>
                        Speed: {last_track.speed_knots:.1f} knots<br>
                        Course: {last_track.course_degrees:.1f}°<br>
                        Time: {last_track.timestamp}
                    """
                ).add_to(m)
        
        logger.info(f"Added {len(vessel_trajectories)} vessel trajectories to map")
        return m
    
    def add_collision_risks(self, m, start_time: datetime, end_time: datetime):
        risks = self.db.query(CollisionRisk).filter(
            CollisionRisk.timestamp >= start_time,
            CollisionRisk.timestamp <= end_time
        ).all()
        
        risk_colors = {
            'critical': 'red',
            'high': 'orange',
            'medium': 'yellow',
            'low': 'green'
        }
        
        for risk in risks:
            track_a = self.db.query(FusedTrack).filter(
                FusedTrack.track_id == risk.track_id_a
            ).first()
            track_b = self.db.query(FusedTrack).filter(
                FusedTrack.track_id == risk.track_id_b
            ).first()
            
            if track_a and track_b:
                mid_lat = (track_a.latitude + track_b.latitude) / 2
                mid_lon = (track_a.longitude + track_b.longitude) / 2
                
                color = risk_colors.get(risk.risk_level, 'gray')
                
                folium.CircleMarker(
                    location=[mid_lat, mid_lon],
                    radius=8,
                    color=color,
                    fill=True,
                    fillColor=color,
                    fillOpacity=0.6,
                    popup=f"""
                        <b>Collision Risk: {risk.risk_level.upper()}</b><br>
                        CPA: {risk.cpa_distance_meters:.0f}m<br>
                        TCPA: {risk.tcpa_minutes:.1f} minutes<br>
                        {risk.mitigation_suggested}
                    """
                ).add_to(m)
                
                folium.PolyLine(
                    [[track_a.latitude, track_a.longitude],
                     [track_b.latitude, track_b.longitude]],
                    color=color,
                    weight=2,
                    opacity=0.5,
                    dash_array='5, 5'
                ).add_to(m)
        
        logger.info(f"Added {len(risks)} collision risk indicators to map")
        return m
    
    def generate_map(self, start_time: datetime, end_time: datetime, output_file: str):
        logger.info(f"Generating maritime map for {start_time} to {end_time}")
        
        m = self.create_base_map()
        m = self.add_vessel_tracks(m, start_time, end_time)
        m = self.add_collision_risks(m, start_time, end_time)
        
        plugins.MiniMap().add_to(m)
        
        m.save(output_file)
        logger.info(f"Map saved to {output_file}")
        
        return m