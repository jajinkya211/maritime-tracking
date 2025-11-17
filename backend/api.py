from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Optional
from backend.database import get_db, FusedTrack, CollisionRisk, Vessel, RawAISMessage, TrackAnnotation, User
from pydantic import BaseModel
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Maritime Vessel Tracking API", version="1.0.0")

class VesselResponse(BaseModel):
    vessel_id: int
    mmsi: int
    name: Optional[str]
    vessel_type: Optional[str]
    length_meters: Optional[float]
    
    class Config:
        from_attributes = True

class TrackResponse(BaseModel):
    track_id: int
    vessel_id: Optional[int]
    timestamp: datetime
    latitude: float
    longitude: float
    speed_knots: float
    course_degrees: float
    
    class Config:
        from_attributes = True

class CollisionRiskResponse(BaseModel):
    risk_id: int
    track_id_a: int
    track_id_b: int
    cpa_distance_meters: float
    tcpa_minutes: float
    risk_level: str
    mitigation_suggested: Optional[str]
    
    class Config:
        from_attributes = True

class AnnotationCreate(BaseModel):
    track_id: int
    user_id: int
    content: str
    annotation_type: str

@app.get("/")
def root():
    return {"message": "Maritime Vessel Tracking API", "version": "1.0.0"}

@app.get("/vessels", response_model=List[VesselResponse])
def get_vessels(
    vessel_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Vessel)
    if vessel_type:
        query = query.filter(Vessel.vessel_type == vessel_type)
    vessels = query.all()
    return vessels

@app.get("/vessels/{vessel_id}", response_model=VesselResponse)
def get_vessel(vessel_id: int, db: Session = Depends(get_db)):
    vessel = db.query(Vessel).filter(Vessel.vessel_id == vessel_id).first()
    if not vessel:
        raise HTTPException(status_code=404, detail="Vessel not found")
    return vessel

@app.get("/tracks", response_model=List[TrackResponse])
def get_tracks(
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    vessel_id: Optional[int] = None,
    limit: int = Query(100, le=1000),
    db: Session = Depends(get_db)
):
    query = db.query(FusedTrack)
    
    if start_time:
        query = query.filter(FusedTrack.timestamp >= start_time)
    if end_time:
        query = query.filter(FusedTrack.timestamp <= end_time)
    if vessel_id:
        query = query.filter(FusedTrack.vessel_id == vessel_id)
    
    tracks = query.order_by(FusedTrack.timestamp.desc()).limit(limit).all()
    return tracks

@app.get("/tracks/{track_id}", response_model=TrackResponse)
def get_track(track_id: int, db: Session = Depends(get_db)):
    track = db.query(FusedTrack).filter(FusedTrack.track_id == track_id).first()
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    return track

@app.get("/collision_risks", response_model=List[CollisionRiskResponse])
def get_collision_risks(
    risk_level: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    limit: int = Query(50, le=500),
    db: Session = Depends(get_db)
):
    query = db.query(CollisionRisk)
    
    if risk_level:
        query = query.filter(CollisionRisk.risk_level == risk_level)
    if start_time:
        query = query.filter(CollisionRisk.timestamp >= start_time)
    if end_time:
        query = query.filter(CollisionRisk.timestamp <= end_time)
    
    risks = query.order_by(CollisionRisk.timestamp.desc()).limit(limit).all()
    return risks

@app.get("/vessel_trajectory/{vessel_id}")
def get_vessel_trajectory(
    vessel_id: int,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    db: Session = Depends(get_db)
):
    query = db.query(FusedTrack).filter(FusedTrack.vessel_id == vessel_id)
    
    if start_time:
        query = query.filter(FusedTrack.timestamp >= start_time)
    if end_time:
        query = query.filter(FusedTrack.timestamp <= end_time)
    
    tracks = query.order_by(FusedTrack.timestamp).all()
    
    trajectory = {
        "vessel_id": vessel_id,
        "points": [
            {
                "timestamp": track.timestamp,
                "latitude": track.latitude,
                "longitude": track.longitude,
                "speed_knots": track.speed_knots,
                "course_degrees": track.course_degrees
            }
            for track in tracks
        ]
    }
    
    return trajectory

@app.post("/annotations")
def create_annotation(annotation: AnnotationCreate, db: Session = Depends(get_db)):
    db_annotation = TrackAnnotation(
        track_id=annotation.track_id,
        user_id=annotation.user_id,
        content=annotation.content,
        annotation_type=annotation.annotation_type
    )
    db.add(db_annotation)
    db.commit()
    db.refresh(db_annotation)
    return {"annotation_id": db_annotation.annotation_id, "status": "created"}

@app.get("/annotations/{track_id}")
def get_track_annotations(track_id: int, db: Session = Depends(get_db)):
    annotations = db.query(TrackAnnotation).filter(
        TrackAnnotation.track_id == track_id
    ).all()
    return annotations

@app.get("/statistics")
def get_statistics(db: Session = Depends(get_db)):
    total_vessels = db.query(Vessel).count()
    total_tracks = db.query(FusedTrack).count()
    total_risks = db.query(CollisionRisk).count()
    critical_risks = db.query(CollisionRisk).filter(
        CollisionRisk.risk_level == 'critical'
    ).count()
    
    return {
        "total_vessels": total_vessels,
        "total_tracks": total_tracks,
        "total_collision_risks": total_risks,
        "critical_risks": critical_risks
    }