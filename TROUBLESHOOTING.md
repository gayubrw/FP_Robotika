# 🐛 TROUBLESHOOTING GUIDE

## Masalah: Robot Tidak Bergerak & Tombol Play Berkedip

### ✅ SOLUSI YANG TELAH DITERAPKAN:

1. **Robot model di-embed langsung ke world file** (tidak pakai external file)
2. **Script run yang lebih robust** dengan error checking
3. **Script debugging** untuk cek topic

---

## 🔧 LANGKAH TESTING:

### 1. Kill semua proses lama
```bash
pkill -f "gz sim"
pkill -f vacuum_
```

### 2. Test Gazebo dulu (tanpa ROS nodes)
```bash
cd /home/gayubaruwa/Desktop/fp-_fixxxxxxxxx
gz sim vacuum_world.sdf
```

**Yang harus terjadi:**
- ✅ Window Gazebo terbuka
- ✅ Robot biru (cylinder) muncul di tengah
- ✅ 5 kotak hijau (dirt) terlihat
- ✅ Obstacles (walls, boxes) ada
- ✅ Tombol PLAY tidak berkedip
- ✅ Bisa klik PLAY dan simulasi berjalan

**Jika masih berkedip:**
- Lihat terminal untuk error messages
- Cek plugin: `gz plugin -l`
- Pastikan gz-sim-diff-drive-system terinstall

### 3. Test topics (di terminal baru saat Gazebo running)
```bash
cd /home/gayubaruwa/Desktop/fp-_fixxxxxxxxx
./check_topics.sh
```

**Yang harus ada:**
- `/cmd_vel` - untuk kontrol robot
- `/odom` - untuk posisi robot
- `/scan` - untuk lidar
- `/camera` - untuk kamera

### 4. Test manual control (cek apakah robot bisa dikontrol)
```bash
# Terminal 1: Gazebo running
gz sim vacuum_world.sdf

# Terminal 2: Kirim perintah manual
gz topic -t /cmd_vel -m gz.msgs.Twist -p "linear: {x: 0.5}, angular: {z: 0.0}"
```

**Robot harus mulai bergerak maju!**

Stop dengan:
```bash
gz topic -t /cmd_vel -m gz.msgs.Twist -p "linear: {x: 0.0}, angular: {z: 0.0}"
```

### 5. Jika manual control berhasil, jalankan full system
```bash
./run_vacuum.sh
```

---

## 🔍 DIAGNOSA MASALAH UMUM:

### Masalah: "No such file or directory: vacuum_robot.sdf"
**Solusi:** ✅ Sudah diperbaiki - robot sekarang embedded di vacuum_world.sdf

### Masalah: Tombol play berkedip terus
**Penyebab:**
- Plugin differential drive tidak ditemukan
- Model error (collision/inertia invalid)
- World file corrupt

**Solusi:**
```bash
# Cek plugin terinstall
gz plugin -l | grep -i diff

# Install jika belum ada
sudo apt install gz-sim8-plugins  # Untuk Harmonic
# atau
sudo apt install libgz-sim8-dev
```

### Masalah: Robot tidak menerima /odom
**Cek:**
```bash
gz topic -e -t /odom
```

**Jika tidak ada data:**
- Differential drive plugin mungkin tidak load
- Cek di terminal Gazebo untuk error messages

### Masalah: Goal Manager terus kirim goal yang sama
**Penyebab:** Odometry callback tidak menerima data

**Fix di vacuum_goal_manager.py:**
```python
# Line 76 - Pastikan topic benar
self.create_subscription(Odometry, '/odom', self.odom_callback, 10)
```

**Cek apakah callback dipanggil:**
Tambahkan di `odom_callback`:
```python
def odom_callback(self, msg):
    """Update posisi robot saat ini"""
    self.current_pose = msg.pose.pose
    self.get_logger().info(f'Odom: x={self.current_pose.position.x:.2f}, y={self.current_pose.position.y:.2f}', once=True)
```

---

## 🎯 QUICK FIX COMMANDS:

```bash
# 1. Bersihkan semua
pkill -f gz
pkill -f vacuum

# 2. Test Gazebo only
gz sim vacuum_world.sdf

# 3. Di terminal lain, cek topics
gz topic -l

# 4. Test manual movement
gz topic -t /cmd_vel -m gz.msgs.Twist -p "linear: {x: 0.3}"

# 5. Stop manual
gz topic -t /cmd_vel -m gz.msgs.Twist -p "linear: {x: 0.0}"

# 6. Jika OK, run full system
./run_vacuum.sh
```

---

## 📊 EXPECTED BEHAVIOR:

Saat sistem berjalan dengan benar:

**Terminal Gazebo:**
```
[Msg] Loaded level [1]
[Msg] Serving world controls on [/world/vacuum_world/control]
```

**Terminal Goal Manager:**
```
[INFO] Goal Manager Started
[INFO] Total waypoints: 7
[INFO] 📍 Goal 1/7: (1.00, 1.00, 0°)
[INFO] ✅ Goal 1 reached!
[INFO] 📍 Goal 2/7: (3.00, 1.00, 0°)
```

**Terminal Controller:**
```
[INFO] 🤖 Vacuum Controller Started!
[INFO] 🚗 Navigating to goal: 1.42m away
[INFO] 🎯 Pursuing dirt! Area: 5234px
[INFO] 🧹 Cleaning dirt! Stopping...
```

---

## 🆘 JIKA MASIH TIDAK JALAN:

1. **Screenshoot error di terminal**
2. **Cek versi Gazebo:**
   ```bash
   gz sim --version
   ```
   Harus: Gazebo Sim 8.x (Harmonic)

3. **Reinstall plugins:**
   ```bash
   sudo apt update
   sudo apt install --reinstall gz-harmonic gz-sim8 gz-sim8-plugins
   ```

4. **Test dengan world minimal:**
   ```bash
   gz sim empty.sdf
   ```
   Jika ini juga berkedip → masalah di instalasi Gazebo

---

**Updated:** December 12, 2025
