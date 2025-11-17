import os
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent

# SQLite database (no server needed!)
DATABASE_URL = f"sqlite:///{BASE_DIR}/maritime_tracking.db"

DATA_DIR = BASE_DIR / "data"
MARITIME_TRAFFIC_FILE = DATA_DIR / "maritime_traffic.csv"

FUSION_PARAMS = {
    "association_threshold_meters": 500,
    "time_sync_window_seconds": 30,
    "confidence_weights": {
        "ais": 0.9,
        "radar": 0.7,
        "satellite": 0.6
    }
}

TRACKING_PARAMS = {
    "process_noise": 0.1,
    "measurement_noise_ais": 10,
    "measurement_noise_radar": 50,
    "measurement_noise_satellite": 30
}

COLLISION_PARAMS = {
    "cpa_warning_distance_meters": 1852,
    "tcpa_warning_minutes": 15,
    "risk_levels": {
        "critical": {"cpa": 500, "tcpa": 5},
        "high": {"cpa": 1000, "tcpa": 10},
        "medium": {"cpa": 1852, "tcpa": 15}
    }
}

VISUALIZATION_PARAMS = {
    "map_center": [1.3, 103.8],
    "map_zoom": 11,
    "track_color_by_type": {
        "Container": "blue",
        "Tanker": "red",
        "Bulk Carrier": "green",
        "Fishing": "orange",
        "Passenger": "purple",
        "Naval": "black"
    }
}