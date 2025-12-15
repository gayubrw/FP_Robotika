# Vacuum Robot Project

Sistem robot vacuum otomatis yang menggabungkan:
- **Vision-based dirt detection** (deteksi kotoran menggunakan kamera)
- **Obstacle avoidance** (menghindari rintangan dengan Lidar)
- **Waypoint-based navigation** (coverage cleaning seperti Smart Vacuum Bot)

## 🏗️ Arsitektur Sistem

```
┌─────────────────────────────────────────────────────────────┐
│                    Gazebo Sim World                         │
│  - Robot vacuum model (differential drive)                 │
│  - Obstacles (walls, boxes, furniture)                     │
│  - Dirt targets (green objects)                            │
└─────────────────────────────────────────────────────────────┘
                          ↓ Sensors ↓
        ┌─────────────────┼─────────────────┐
        │                 │                 │
    📷 Camera        📡 Lidar          🧭 IMU
        │                 │                 │
        └─────────────────┼─────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│              Vacuum Controller (Main Brain)                 │
│                                                             │
│  Behavior Priority:                                         │
│  1. 🛡️  SAFETY: Obstacle avoidance                         │
│  2. 🧹 TASK: Dirt cleaning                                 │
│  3. 🗺️  NAVIGATION: Waypoint following                      │
└─────────────────────────────────────────────────────────────┘
                          ↓
                    /cmd_vel topic
                          ↓
              Differential Drive Plugin
```

## 📁 File Structure

```
fp-_fixxxxxxxxx/
├── vacuum_robot.sdf          # Model robot (sensor + differential drive)
├── vacuum_world.sdf          # World dengan obstacles & dirt
├── vacuum_controller.py      # Main control logic
├── vacuum_goal_manager.py    # Waypoint sequencing
├── vacuum_odometry.py        # Odometry calculation (optional)
├── run_vacuum.sh             # Launch script
└── README.md                 # Documentation
```

## 🚀 Cara Menjalankan

### Opsi 1: Menggunakan Launch Script (RECOMMENDED)

```bash
cd /home/gayubaruwa/Desktop/fp-_fixxxxxxxxx
chmod +x run_vacuum.sh
./run_vacuum.sh
```

### Opsi 2: Manual (Step by Step)

**Terminal 1 - Gazebo:**
```bash
cd /home/gayubaruwa/Desktop/fp-_fixxxxxxxxx
gz sim vacuum_world.sdf -r
```

**Terminal 2 - Goal Manager:**
```bash
cd /home/gayubaruwa/Desktop/fp-_fixxxxxxxxx
python3 vacuum_goal_manager.py
```

**Terminal 3 - Controller:**
```bash
cd /home/gayubaruwa/Desktop/fp-_fixxxxxxxxx
python3 vacuum_controller.py
```

## 🎮 Logika Kontrol

### 1. **Obstacle Avoidance (Priority 1 - SAFETY)**

```python
if obstacle_distance < 0.4m:
    # KRITIS! Mundur sambil belok
    linear_x = -0.2
    angular_z = 0.6
    
elif obstacle_distance < 0.8m:
    # Ada obstacle, belok di tempat
    linear_x = 0.0
    angular_z = 0.5
```

### 2. **Dirt Detection & Cleaning (Priority 2 - TASK)**

```python
if dirt_detected:
    # Hitung error centering
    error = center_screen - dirt_center_x
    
    # P-controller untuk smooth tracking
    angular_z = 0.004 * error
    linear_x = 0.3
    
    if dirt_area > 20000:  # Sudah sangat dekat
        # STOP dan bersihkan
        linear_x = 0.0
```

### 3. **Waypoint Navigation (Priority 3 - NAVIGATION)**

```python
# Waypoint sequence (coverage pattern)
goals = [
    [1.0, 1.0, 0],      # Kanan depan
    [3.0, 1.0, 0],      # Kanan jauh
    [3.0, -1.0, -90],   # Kanan belakang
    [1.0, -1.0, 180],   # Tengah belakang
    [-1.0, -1.0, 180],  # Kiri belakang
    [-1.0, 1.0, 90],    # Kiri depan
    [0.0, 0.0, 0]       # Kembali ke origin
]

# Navigate dengan angle correction
angle_error = angle_to_goal - current_yaw
linear_x = min(0.4, distance * 0.5)
angular_z = 0.5 * angle_error
```

## 🔧 Konfigurasi & Parameter

### Robot Specifications (vacuum_robot.sdf)
- **Wheel separation**: 0.4m
- **Wheel radius**: 0.08m
- **Lidar**: 360 samples, 360° FOV, 10m range
- **Camera**: 640x480, 60° FOV
- **Max speed**: 0.5 m/s linear, 1.0 rad/s angular

### Detection Thresholds
- **Critical distance**: 0.4m (mundur!)
- **Safe distance**: 0.8m (belok)
- **Goal reached**: 0.5m tolerance
- **Dirt min area**: 500 pixels

### Color Detection (HSV)
- **Green dirt**: H(35-85), S(100-255), V(100-255)

## 📊 Topics & Communication

```
Publishers:
  /cmd_vel              (Twist)          - Velocity commands
  /goal_pose            (PoseStamped)    - Current waypoint
  /cleaning_status      (String)         - System status

Subscribers:
  /scan                 (LaserScan)      - Lidar data
  /camera               (Image)          - Camera feed
  /odom                 (Odometry)       - Robot position
```

## 🎯 Perbedaan dengan Smart Vacuum Bot

| Fitur | Smart Vacuum Bot | Vacuum Robot Ini |
|-------|-----------------|------------------|
| Platform | ROS 1 Melodic | **ROS 2 Jazzy** |
| Simulator | Gazebo Classic | **Gazebo Sim** |
| Hardware | Raspberry Pi + Arduino | **Pure Simulation** |
| Dirt Detection | ❌ None | ✅ **Vision-based** |
| Obstacle Avoidance | move_base stack | ✅ **Reactive control** |
| Coverage | Waypoint-based | ✅ **Waypoint + vision** |
| Behavior Priority | Single-mode | ✅ **Multi-level FSM** |

## 🐛 Troubleshooting

**Robot tidak bergerak:**
```bash
# Check topic
gz topic -l | grep cmd_vel
gz topic -e -t /cmd_vel

# Check plugin
gz model -m vacuum_robot -i
```

**Camera tidak mendeteksi kotoran:**
- Pastikan window OpenCV muncul
- Cek warna HSV range (sesuaikan lighting)
- Verifikasi topic: `gz topic -e -t /camera`

**Lidar tidak detect obstacle:**
```bash
gz topic -e -t /scan
# Periksa values, pastikan ada yang < 10.0
```

## 📝 Customization

### Menambah Waypoint
Edit `vacuum_goal_manager.py`:
```python
self.goal_points = [
    [x1, y1, theta1],
    [x2, y2, theta2],
    # Tambahkan di sini
]
```

### Mengubah Warna Target
Edit `vacuum_controller.py`:
```python
# Untuk kotoran warna merah
lower_color = np.array([0, 100, 100])
upper_color = np.array([10, 255, 255])
```

### Menambah Obstacle
Edit `vacuum_world.sdf`, copy model box/cylinder dan ubah pose.

## 📚 Referensi

- **Smart Vacuum Bot**: https://github.com/atacanguzelkaya/Smart_Vacuum_Bot
- **Gazebo Sim**: https://gazebosim.org/
- **ROS 2 Jazzy**: https://docs.ros.org/en/jazzy/

## ✨ Features Highlight

✅ **Vision-based cleaning** - Robot aktif mencari kotoran  
✅ **Multi-sensor fusion** - Lidar + Camera + IMU  
✅ **Behavior prioritization** - Safety first!  
✅ **Smooth pursuit** - P-controller untuk tracking  
✅ **Coverage planning** - Waypoint sequence  
✅ **Reactive avoidance** - Backward motion saat kritis  

---

**Author**: Adaptasi dari Smart Vacuum Bot untuk ROS 2 Jazzy  
**Date**: December 2025
