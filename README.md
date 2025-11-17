# Maritime Vessel Tracking & Collision Avoidance System

> A real-time multi-sensor fusion pipeline for tracking ships and predicting collision risks in busy shipping lanes.

Ever wondered how port authorities manage thousands of ships without them crashing into each other? This project shows you exactly how it's done, using the same algorithms that power modern maritime traffic control systems.

---

## What Does This Do?

Imagine you're monitoring the Singapore Strait - one of the world's busiest shipping lanes with over 1,000 ships passing through daily. Your job is to:

1. **Track every vessel** using multiple sensors (some accurate but slow, others fast but noisy)
2. **Predict where they'll be** in the next few minutes
3. **Detect potential collisions** before they happen
4. **Alert ship captains** with recommended actions

This system does exactly that. It combines data from AIS transponders, marine radar, and satellites to create a unified "picture" of maritime traffic, then uses predictive algorithms to spot danger before it becomes critical.

---

## Why Maritime Instead of Cars?

You might be familiar with self-driving car projects (like nuScenes). Ships are way harder:

- **Ships can't stop quickly** - a cargo vessel needs 3-5 km to stop (cars need ~50m)
- **Open water navigation** - no lanes, roads, or traffic lights
- **Massive scale** - tracking happens over 75+ km ranges (cars track 200m)
- **Sensor uncertainty** - satellites update every 30 minutes, radar every few seconds
- **High stakes** - collision = environmental disaster + hundreds of millions in damages

But here's the cool part: **the math is the same**. Kalman filters, Hungarian matching, and sensor fusion work for both ships and autonomous cars. Learn it once, apply it anywhere.

---

## Key Features

- **Multi-sensor fusion** - Combines AIS, radar, and satellite data using Hungarian algorithm
- **Real-time tracking** - Kalman filters predict vessel positions even when sensors disagree
- **Collision prediction** - CPA/TCPA algorithms calculate closest approach and time to collision
- **Interactive visualization** - See all ships and collision risks on a live map
- **REST API** - Query vessel positions, trajectories, and risks programmatically
- **SQLite database** - Full history of all tracks and sensor readings
- **Synthetic data generator** - Creates realistic maritime traffic scenarios for testing

---

## Tech Stack

- **Python 3.11+** - Core language
- **SQLAlchemy + SQLite** - Database ORM and storage (no server needed!)
- **NumPy + SciPy** - Numerical computing and optimization
- **FilterPy** - Kalman filter implementation
- **Pandas** - Data manipulation
- **FastAPI** - Modern REST API framework
- **Folium** - Interactive maps (built on Leaflet.js)
- **Matplotlib** - Data visualization

---

## Quick Start

### Prerequisites

- Python 3.11 or higher
- pip package manager
- That's it! (No database server, no Docker, no complications)

### Installation
```bash
# Clone the repository
git clone https://github.com/jajinkya211/maritime-tracking.git
cd maritime-tracking

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the pipeline
python run_pipeline.py
```

### What Happens Next?

The pipeline will:
1. Generate synthetic AIS data (50 vessels, 2 hours of traffic)
2. Create synthetic radar and satellite observations
3. Fuse all sensor data into unified tracks
4. Run Kalman filters to smooth trajectories
5. Detect collision risks using CPA/TCPA algorithms
6. Generate visualizations

**Total time: ~30 seconds**

### View Results
```bash
# Open the interactive map
open maritime_map.html

# View analytics
open traffic_heatmap.png
open collision_timeline.png
open vessel_types.png
```

### Start the API Server
```bash
python run_api.py
```

Then open http://localhost:8000/docs in your browser to see the interactive API documentation.

---

## What You'll See

### Interactive Map

![Maritime Map Preview](https://via.placeholder.com/800x400/1e90ff/ffffff?text=Interactive+Vessel+Tracking+Map)

- **Blue/red/green lines** - Vessel trajectories (color = vessel type)
- **Colored dots** - Current vessel positions
- **Red/orange/yellow circles** - Collision risk zones
- **Hover over vessels** - See name, speed, course, and heading

### Collision Risk Timeline

Shows when dangerous situations occur over time:
- **Red dots** = Critical risk (collision in <5 minutes)
- **Orange dots** = High risk (collision in <10 minutes)
- **Yellow dots** = Medium risk (monitor closely)

### Traffic Heatmap

See where vessels congregate - helps identify bottlenecks and high-traffic zones.

---

## Project Structure
```
maritime-tracking/
├── backend/                    # Core pipeline and algorithms
│   ├── database.py            # SQLAlchemy ORM models
│   ├── ais_ingestion.py       # Loads AIS transponder data
│   ├── radar_processor.py     # Generates synthetic radar contacts
│   ├── satellite_handler.py   # Processes satellite observations
│   ├── fusion_engine.py       # Multi-sensor fusion (Hungarian algorithm)
│   ├── tracking.py            # Kalman filter tracking
│   ├── collision_detector.py  # CPA/TCPA collision prediction
│   └── api.py                 # FastAPI REST endpoints
├── frontend/                   # Visualization
│   ├── map_visualizer.py      # Folium-based interactive maps
│   └── dashboard.py           # Matplotlib analytics charts
├── config/
│   └── settings.py            # Configuration parameters
├── data/
│   └── generate_synthetic_ais.py  # Realistic traffic generator
├── tests/                      # Unit tests
├── run_pipeline.py            # Main execution script
├── run_api.py                 # API server launcher
├── requirements.txt           # Python dependencies
└── README.md                  # You are here!
```

---

## How It Works (The Interesting Parts)

### 1. Sensor Fusion (The Hard Part)

**Problem:** You have three sensors looking at the same ship:
- AIS says the ship is at `(1.300, 103.800)`
- Radar says there's something at `(1.301, 103.802)` 
- Satellite says vessel detected at `(1.299, 103.798)`

**Are these the same ship or three different ships?**

**Solution:** Hungarian algorithm (`backend/fusion_engine.py`)
```python
# Calculate distance between all detection pairs
# Find the assignment that minimizes total distance
# If distance < 500m and time < 30s → same vessel!
```

**Why this matters:** Without fusion, you'd think there are 3 ships when there's only 1. With fusion, you get a more accurate position by combining all sensors.

### 2. Kalman Filters (The Smart Part)

**Problem:** Sensors are noisy. AIS updates every 10 seconds, radar every 2 seconds, satellites every 30 minutes. How do you track smoothly?

**Solution:** Kalman filter (`backend/tracking.py`)

Think of it like this:
- You **predict** where the ship should be (based on last position + velocity)
- You **measure** where sensors say it is (with noise)
- You **update** by taking a weighted average (trust prediction more if sensors are noisy)

**Why this matters:** Ships don't teleport. If a sensor says a ship jumped 5km in 1 second, the Kalman filter says "nah, probably sensor noise" and smooths it out.

### 3. Collision Detection (The Critical Part)

**Problem:** With 50 ships moving in different directions, how do you know which pairs might collide?

**Solution:** CPA/TCPA algorithm (`backend/collision_detector.py`)

For every pair of ships:
- Calculate their **relative velocity** (how fast they're approaching)
- Find the **closest point of approach** (CPA) - minimum distance they'll reach
- Calculate **time to CPA** (TCPA) - when that minimum happens

If `CPA < 500m` and `TCPA < 5 minutes` → **CRITICAL COLLISION RISK! 🚨**

**Why this matters:** Ships need miles to stop. By the time captains see each other, it's too late. This system gives 15+ minutes of warning.

---

## API Examples

### Get All Vessels
```bash
curl http://localhost:8000/vessels
```

### Get Critical Collision Risks
```bash
curl "http://localhost:8000/collision_risks?risk_level=critical"
```

### Get Vessel Trajectory
```bash
curl http://localhost:8000/vessel_trajectory/1
```

### Get System Statistics
```bash
curl http://localhost:8000/statistics
```

Response:
```json
{
  "total_vessels": 50,
  "total_tracks": 1423,
  "total_collision_risks": 127,
  "critical_risks": 8
}
```

---

## Configuration

Edit `config/settings.py` to customize:

### Fusion Parameters
```python
FUSION_PARAMS = {
    "association_threshold_meters": 500,  # How close to match detections
    "time_sync_window_seconds": 30,       # How recent for same vessel
    "confidence_weights": {
        "ais": 0.9,      # AIS is most accurate
        "radar": 0.7,    # Radar is good but noisier
        "satellite": 0.6 # Satellites are least frequent
    }
}
```

### Collision Sensitivity
```python
COLLISION_PARAMS = {
    "cpa_warning_distance_meters": 1852,  # 1 nautical mile
    "tcpa_warning_minutes": 15,           # 15 minutes ahead
}
```

---

## Running Tests
```bash
pytest tests/ -v
```

Tests cover:
- Sensor fusion accuracy
- Kalman filter predictions
- Collision detection logic

---

## What Makes This Special?

Most maritime tracking tutorials show you how to parse AIS data. This project goes **way beyond**:

1. **Multi-sensor fusion** - Most projects use AIS only. We combine three sensor types.
2. **Predictive tracking** - Not just showing where ships are, but where they'll be.
3. **Real algorithms** - Hungarian matching and Kalman filters are what professionals use.
4. **Complete system** - From raw sensor data to interactive visualization to REST API.
5. **Realistic scenarios** - Synthetic data generator creates believable traffic patterns.

---

## Future Enhancements

Want to take this further? Ideas:

- [ ] Connect to real AIS feeds (AISHub, MarineTraffic APIs)
- [ ] Add weather/current data for better predictions
- [ ] Implement automatic route planning (collision avoidance)
- [ ] Machine learning for vessel behavior prediction
- [ ] Multi-vessel convoy coordination
- [ ] React/Vue.js web dashboard
- [ ] Mobile app for ship captains

---

## Contributing

Pull requests welcome! Areas that could use help:

- Optimization for 1000+ vessels
- More sophisticated collision avoidance algorithms
- Integration with real maritime data sources
- Better visualization options
- Documentation improvements

---

## Learn More

### Key Concepts
- **Kalman Filters**: [Interactive tutorial](https://www.kalmanfilter.net/)
- **Hungarian Algorithm**: [Brilliant.org explanation](https://brilliant.org/wiki/hungarian-matching/)
- **AIS Protocol**: [Wikipedia](https://en.wikipedia.org/wiki/Automatic_identification_system)
- **CPA/TCPA**: Maritime collision regulations (COLREGS)

### Similar Projects
- **nuScenes**: Autonomous driving dataset (cars instead of ships)
- **BEVFusion**: Multi-sensor fusion for self-driving
- **AIS Analysis**: Most focus on data visualization, not prediction

---

## License

MIT License - Free for academic and commercial use.

---

## Acknowledgments

- **FilterPy** - Kalman filter implementation
- **Folium** - Beautiful interactive maps
- **FastAPI** - Modern Python web framework
- Inspired by real maritime traffic control systems used in Singapore, Rotterdam, and Hong Kong

---

## Questions?

Open an issue or reach out! This project was built to help people learn sensor fusion and predictive tracking. If something's unclear, that's a bug in the documentation, not in your understanding.

---

**Drop a '⭐️' if you like this**
