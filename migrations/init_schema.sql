cat > migrations/init_schema.sql << 'EOF'
-- No PostGIS needed, use lat/lon directly

CREATE TABLE maritime_zones (
    zone_id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sensors (
    sensor_id SERIAL PRIMARY KEY,
    sensor_type VARCHAR(50) NOT NULL,
    name VARCHAR(255),
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    coverage_radius_meters FLOAT,
    status VARCHAR(50) DEFAULT 'active',
    metadata JSONB
);

CREATE TABLE time_windows (
    window_id SERIAL PRIMARY KEY,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP NOT NULL,
    duration_seconds FLOAT
);

CREATE TABLE vessels (
    vessel_id SERIAL PRIMARY KEY,
    mmsi BIGINT UNIQUE NOT NULL,
    name VARCHAR(255),
    imo VARCHAR(20),
    vessel_type VARCHAR(100),
    length_meters FLOAT,
    beam_meters FLOAT,
    draft_meters FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE raw_ais_messages (
    msg_id SERIAL PRIMARY KEY,
    mmsi BIGINT NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    speed_knots FLOAT,
    course_degrees FLOAT,
    heading_degrees FLOAT,
    nav_status VARCHAR(50),
    vessel_type VARCHAR(100),
    FOREIGN KEY (mmsi) REFERENCES vessels(mmsi)
);

CREATE TABLE radar_contacts (
    contact_id SERIAL PRIMARY KEY,
    sensor_id INT,
    timestamp TIMESTAMP NOT NULL,
    range_meters FLOAT,
    bearing_degrees FLOAT,
    doppler_speed FLOAT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    confidence FLOAT,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
);

CREATE TABLE satellite_observations (
    obs_id SERIAL PRIMARY KEY,
    sensor_id INT,
    timestamp TIMESTAMP NOT NULL,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    vessel_length_estimate FLOAT,
    image_quality FLOAT,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
);

CREATE TABLE fused_tracks (
    track_id SERIAL PRIMARY KEY,
    window_id INT,
    vessel_id INT,
    timestamp TIMESTAMP NOT NULL,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    velocity_x FLOAT,
    velocity_y FLOAT,
    speed_knots FLOAT,
    course_degrees FLOAT,
    state_vector JSONB,
    covariance_matrix JSONB,
    fusion_method VARCHAR(50),
    sensor_sources JSONB,
    FOREIGN KEY (window_id) REFERENCES time_windows(window_id),
    FOREIGN KEY (vessel_id) REFERENCES vessels(vessel_id)
);

CREATE TABLE collision_risks (
    risk_id SERIAL PRIMARY KEY,
    track_id_a INT NOT NULL,
    track_id_b INT NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    cpa_distance_meters FLOAT,
    tcpa_minutes FLOAT,
    risk_level VARCHAR(20),
    relative_bearing FLOAT,
    closest_approach_time TIMESTAMP,
    mitigation_suggested TEXT,
    FOREIGN KEY (track_id_a) REFERENCES fused_tracks(track_id),
    FOREIGN KEY (track_id_b) REFERENCES fused_tracks(track_id)
);

CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255),
    role VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE track_annotations (
    annotation_id SERIAL PRIMARY KEY,
    track_id INT NOT NULL,
    user_id INT NOT NULL,
    content TEXT,
    annotation_type VARCHAR(50),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (track_id) REFERENCES fused_tracks(track_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE INDEX idx_ais_timestamp ON raw_ais_messages(timestamp);
CREATE INDEX idx_ais_mmsi ON raw_ais_messages(mmsi);
CREATE INDEX idx_fused_tracks_timestamp ON fused_tracks(timestamp);
CREATE INDEX idx_collision_risks_timestamp ON collision_risks(timestamp);
