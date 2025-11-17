import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from sqlalchemy.orm import Session
from backend.database import FusedTrack, CollisionRisk, Vessel
from datetime import datetime
import numpy as np
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MaritimeDashboard:
    def __init__(self, db_session: Session):
        self.db = db_session
    
    def plot_vessel_speeds(self, vessel_id: int, output_file: str):
        tracks = self.db.query(FusedTrack).filter(
            FusedTrack.vessel_id == vessel_id
        ).order_by(FusedTrack.timestamp).all()
        
        if not tracks:
            logger.warning(f"No tracks found for vessel {vessel_id}")
            return
        
        timestamps = [track.timestamp for track in tracks]
        speeds = [track.speed_knots for track in tracks]
        
        vessel = self.db.query(Vessel).filter(Vessel.vessel_id == vessel_id).first()
        vessel_name = vessel.name if vessel else f"Vessel {vessel_id}"
        
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(timestamps, speeds, marker='o', linewidth=2, markersize=4)
        ax.set_xlabel('Time', fontsize=12)
        ax.set_ylabel('Speed (knots)', fontsize=12)
        ax.set_title(f'Speed Profile: {vessel_name}', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3)
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(output_file, dpi=150)
        plt.close()
        
        logger.info(f"Speed plot saved to {output_file}")
    
    def plot_collision_risk_timeline(self, start_time: datetime, end_time: datetime, output_file: str):
        risks = self.db.query(CollisionRisk).filter(
            CollisionRisk.timestamp >= start_time,
            CollisionRisk.timestamp <= end_time
        ).order_by(CollisionRisk.timestamp).all()
        
        if not risks:
            logger.warning("No collision risks found in time range")
            return
        
        risk_levels = {'critical': 3, 'high': 2, 'medium': 1, 'low': 0}
        
        timestamps = [risk.timestamp for risk in risks]
        risk_values = [risk_levels.get(risk.risk_level, 0) for risk in risks]
        colors = ['red' if v == 3 else 'orange' if v == 2 else 'yellow' if v == 1 else 'green' for v in risk_values]
        
        fig, ax = plt.subplots(figsize=(14, 6))
        ax.scatter(timestamps, risk_values, c=colors, s=100, alpha=0.6, edgecolors='black')
        ax.set_xlabel('Time', fontsize=12)
        ax.set_ylabel('Risk Level', fontsize=12)
        ax.set_title('Collision Risk Timeline', fontsize=14, fontweight='bold')
        ax.set_yticks([0, 1, 2, 3])
        ax.set_yticklabels(['Low', 'Medium', 'High', 'Critical'])
        ax.grid(True, alpha=0.3)
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(output_file, dpi=150)
        plt.close()
        
        logger.info(f"Risk timeline plot saved to {output_file}")
    
    def plot_traffic_heatmap(self, start_time: datetime, end_time: datetime, output_file: str):
        tracks = self.db.query(FusedTrack).filter(
            FusedTrack.timestamp >= start_time,
            FusedTrack.timestamp <= end_time
        ).all()
        
        if not tracks:
            logger.warning("No tracks found in time range")
            return
        
        lats = [track.latitude for track in tracks]
        lons = [track.longitude for track in tracks]
        
        fig, ax = plt.subplots(figsize=(10, 10))
        
        heatmap, xedges, yedges = np.histogram2d(lons, lats, bins=50)
        extent = [xedges[0], xedges[-1], yedges[0], yedges[-1]]
        
        im = ax.imshow(heatmap.T, extent=extent, origin='lower', cmap='hot', aspect='auto', alpha=0.7)
        ax.set_xlabel('Longitude', fontsize=12)
        ax.set_ylabel('Latitude', fontsize=12)
        ax.set_title('Maritime Traffic Density Heatmap', fontsize=14, fontweight='bold')
        plt.colorbar(im, ax=ax, label='Vessel Count')
        plt.tight_layout()
        plt.savefig(output_file, dpi=150)
        plt.close()
        
        logger.info(f"Traffic heatmap saved to {output_file}")
    
    def plot_vessel_type_distribution(self, output_file: str):
        vessels = self.db.query(Vessel).all()
        
        type_counts = {}
        for vessel in vessels:
            vtype = vessel.vessel_type or 'Unknown'
            type_counts[vtype] = type_counts.get(vtype, 0) + 1
        
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.bar(type_counts.keys(), type_counts.values(), color='steelblue', edgecolor='black')
        ax.set_xlabel('Vessel Type', fontsize=12)
        ax.set_ylabel('Count', fontsize=12)
        ax.set_title('Vessel Fleet Composition', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='y')
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        plt.savefig(output_file, dpi=150)
        plt.close()
        
        logger.info(f"Vessel type distribution saved to {output_file}")