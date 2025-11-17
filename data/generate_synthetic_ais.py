import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

np.random.seed(42)
random.seed(42)

VESSEL_TYPES = {
    'Container': {'speed_range': (18, 22), 'count': 15},
    'Tanker': {'speed_range': (12, 16), 'count': 12},
    'Bulk Carrier': {'speed_range': (13, 17), 'count': 10},
    'Fishing': {'speed_range': (5, 10), 'count': 8},
    'Passenger': {'speed_range': (20, 25), 'count': 3},
    'Naval': {'speed_range': (15, 20), 'count': 2}
}

STRAIT_BOUNDS = {
    'lat_min': 1.00,    # More spread out
    'lat_max': 1.60,    # Bigger area
    'lon_min': 103.50,
    'lon_max': 104.10
}

NAV_STATUSES = ['Under way using engine', 'At anchor', 'Moored', 'Engaged in fishing']

def generate_vessel_registry():
    vessels = []
    vessel_id = 1
    
    for vessel_type, params in VESSEL_TYPES.items():
        for i in range(params['count']):
            mmsi = 200000000 + vessel_id * 1000 + random.randint(0, 999)
            vessels.append({
                'vessel_id': vessel_id,
                'mmsi': mmsi,
                'name': f"{vessel_type[:3].upper()}-{vessel_id:03d}",
                'imo': f"IMO{9000000 + vessel_id}",
                'vessel_type': vessel_type,
                'length_meters': random.uniform(50, 350),
                'beam_meters': random.uniform(10, 50),
                'draft_meters': random.uniform(5, 15)
            })
            vessel_id += 1
    
    return vessels

def generate_traffic_lanes():
    lanes = [
        {'start': (1.22, 103.72), 'end': (1.38, 103.88), 'course': 45},
        {'start': (1.38, 103.72), 'end': (1.22, 103.88), 'course': 135},
        {'start': (1.25, 103.71), 'end': (1.35, 103.89), 'course': 75},
        {'start': (1.21, 103.80), 'end': (1.39, 103.80), 'course': 0}
    ]
    return lanes

def meters_to_degrees(meters, latitude):
    meters_per_degree_lat = 111320
    meters_per_degree_lon = 111320 * np.cos(np.radians(latitude))
    return meters / meters_per_degree_lat, meters / meters_per_degree_lon

def generate_vessel_trajectory(vessel, start_time, duration_seconds, lane):
    messages = []
    current_time = start_time
    
    speed_knots = random.uniform(*VESSEL_TYPES[vessel['vessel_type']]['speed_range'])
    speed_ms = speed_knots * 0.514444
    
    start_lat, start_lon = lane['start']
    end_lat, end_lon = lane['end']
    base_course = lane['course']
    
    lat_offset = random.uniform(-0.02, 0.02)
    lon_offset = random.uniform(-0.02, 0.02)
    current_lat = start_lat + lat_offset
    current_lon = start_lon + lon_offset
    
    course_variation = random.uniform(-15, 15)
    course = (base_course + course_variation) % 360
    heading = course + random.uniform(-5, 5)
    
    nav_status = random.choice(NAV_STATUSES)
    if nav_status == 'At anchor':
        speed_knots = 0
        speed_ms = 0
    
    time_step = random.randint(10, 30)
    
    for t in range(0, duration_seconds, time_step):
        if speed_ms > 0:
            distance_traveled = speed_ms * time_step
            dlat, dlon = meters_to_degrees(distance_traveled, current_lat)
            
            current_lat += dlat * np.cos(np.radians(course))
            current_lon += dlon * np.sin(np.radians(course))
            
            if not (STRAIT_BOUNDS['lat_min'] <= current_lat <= STRAIT_BOUNDS['lat_max'] and
                    STRAIT_BOUNDS['lon_min'] <= current_lon <= STRAIT_BOUNDS['lon_max']):
                break
            
            course += random.uniform(-2, 2)
            course = course % 360
            speed_knots += random.uniform(-0.5, 0.5)
            speed_knots = max(0, speed_knots)
        
        messages.append({
            'mmsi': vessel['mmsi'],
            'timestamp': current_time + timedelta(seconds=t),
            'latitude': current_lat,
            'longitude': current_lon,
            'speed_knots': speed_knots,
            'course_degrees': course,
            'heading_degrees': heading % 360,
            'nav_status': nav_status,
            'vessel_type': vessel['vessel_type']
        })
    
    return messages

def create_near_miss_scenario(vessels, start_time, base_lat, base_lon):
    messages = []
    
    vessel_a = random.choice([v for v in vessels if v['vessel_type'] == 'Container'])
    vessel_b = random.choice([v for v in vessels if v['vessel_type'] == 'Tanker'])
    
    current_time = start_time + timedelta(minutes=45)
    
    for t in range(0, 600, 15):
        time = current_time + timedelta(seconds=t)
        
        progress = t / 600.0
        
        lat_a = base_lat + 0.01 * (1 - progress)
        lon_a = base_lon + 0.01 * progress
        
        lat_b = base_lat + 0.01 * progress
        lon_b = base_lon + 0.01 * (1 - progress)
        
        messages.append({
            'mmsi': vessel_a['mmsi'],
            'timestamp': time,
            'latitude': lat_a,
            'longitude': lon_a,
            'speed_knots': 20,
            'course_degrees': 45,
            'heading_degrees': 45,
            'nav_status': 'Under way using engine',
            'vessel_type': vessel_a['vessel_type']
        })
        
        messages.append({
            'mmsi': vessel_b['mmsi'],
            'timestamp': time,
            'latitude': lat_b,
            'longitude': lon_b,
            'speed_knots': 14,
            'course_degrees': 135,
            'heading_degrees': 135,
            'nav_status': 'Under way using engine',
            'vessel_type': vessel_b['vessel_type']
        })
    
    return messages

def generate_complete_dataset():
    vessels = generate_vessel_registry()
    lanes = generate_traffic_lanes()
    
    start_time = datetime(2024, 11, 15, 8, 0, 0)
    duration_seconds = 7200
    
    all_messages = []
    
    for vessel in vessels:
        if random.random() < 0.95:
            lane = random.choice(lanes)
            trajectory = generate_vessel_trajectory(vessel, start_time, duration_seconds, lane)
            all_messages.extend(trajectory)
    
    near_miss_messages = create_near_miss_scenario(
        vessels, start_time,
        base_lat=1.30, base_lon=103.80
    )
    all_messages.extend(near_miss_messages)
    
    df = pd.DataFrame(all_messages)
    df = df.sort_values('timestamp')
    
    return df, vessels

if __name__ == '__main__':
    print("Generating synthetic maritime traffic dataset...")
    ais_data, vessel_registry = generate_complete_dataset()
    
    output_path = 'maritime_traffic.csv'
    ais_data.to_csv(output_path, index=False)
    print(f"Generated {len(ais_data)} AIS messages for {len(vessel_registry)} vessels")
    print(f"Dataset saved to {output_path}")
    
    vessel_df = pd.DataFrame(vessel_registry)
    vessel_df.to_csv('vessel_registry.csv', index=False)
    print(f"Vessel registry saved to vessel_registry.csv")
    
    print("\nDataset Statistics:")
    print(f"Time range: {ais_data['timestamp'].min()} to {ais_data['timestamp'].max()}")
    print(f"Unique vessels: {ais_data['mmsi'].nunique()}")
    print(f"Vessel types: {ais_data['vessel_type'].value_counts().to_dict()}")