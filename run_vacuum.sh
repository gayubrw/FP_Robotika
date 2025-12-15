#!/bin/bash
# Script untuk menjalankan Vacuum Robot System
# Tanpa perlu ROS package (standalone mode)

echo "🤖 Starting Vacuum Robot System..."
echo "=================================="

# Cek apakah Gazebo Sim sudah terinstall
if ! command -v gz &> /dev/null; then
    echo "❌ Error: Gazebo Sim tidak ditemukan!"
    echo "Install dengan: sudo apt install gz-harmonic"
    exit 1
fi

# Cek ROS 2
if [ -z "$ROS_DISTRO" ]; then
    echo "⚠️  ROS 2 belum di-source. Mencoba source..."
    source /opt/ros/jazzy/setup.bash 2>/dev/null || source /opt/ros/humble/setup.bash 2>/dev/null
fi

# Set directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo "📂 Working directory: $SCRIPT_DIR"

# Cek file penting
if [ ! -f "vacuum_world.sdf" ]; then
    echo "❌ Error: vacuum_world.sdf tidak ditemukan!"
    exit 1
fi

# Make Python scripts executable
chmod +x vacuum_goal_manager.py vacuum_controller.py vacuum_odometry.py 2>/dev/null

# Kill existing processes
echo "🧹 Cleaning up old processes..."
pkill -f "gz sim" 2>/dev/null
pkill -f "vacuum_goal_manager.py" 2>/dev/null
pkill -f "vacuum_controller.py" 2>/dev/null
sleep 1

# 1. Launch Gazebo Sim di background
echo ""
echo "🚀 Step 1: Launching Gazebo Sim..."
echo "   Tunggu hingga Gazebo window muncul..."
gz sim vacuum_world.sdf -r &
GZ_PID=$!
sleep 8  # Beri waktu lebih untuk load

# Check apakah Gazebo running
if ! ps -p $GZ_PID > /dev/null; then
    echo "❌ Error: Gazebo gagal start!"
    echo "   Coba manual: gz sim vacuum_world.sdf"
    exit 1
fi

echo "   ✓ Gazebo started (PID: $GZ_PID)"

# 1b. Start ROS-Gazebo Bridge (CRITICAL!)
echo ""
echo "🌉 Step 1b: Starting ROS-Gazebo Bridge..."

# Check if ros_gz_bridge exists
if command -v ros2 &> /dev/null && ros2 pkg list 2>/dev/null | grep -q ros_gz_bridge; then
    echo "   Using ros_gz_bridge (BIDIRECTIONAL)..."
    ros2 run ros_gz_bridge parameter_bridge \
        /cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist \
        /odom@nav_msgs/msg/Odometry[gz.msgs.Odometry \
        /scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan \
        /camera@sensor_msgs/msg/Image[gz.msgs.Image > /tmp/bridge.log 2>&1 &
    BRIDGE_PID=$!
    sleep 2
    echo "   ✓ Bridge started (PID: $BRIDGE_PID)"
else
    echo "   ⚠️  ros_gz_bridge not found - using direct Gazebo topics"
    echo "   If robot doesn't move, install: sudo apt install ros-jazzy-ros-gz-bridge"
    BRIDGE_PID=""
fi

# 2. Launch Goal Manager
echo ""
echo "📍 Step 2: Starting Goal Manager..."
python3 vacuum_goal_manager.py &
GOAL_PID=$!
sleep 2

echo "   ✓ Goal Manager started (PID: $GOAL_PID)"

# 3. Launch Vacuum Controller
echo ""
echo "🧠 Step 3: Starting Vacuum Controller..."
python3 vacuum_controller.py &
CTRL_PID=$!
sleep 1

echo "   ✓ Controller started (PID: $CTRL_PID)"

echo ""
echo "=================================="
echo "✅ All systems running!"
echo "=================================="
echo "Process IDs:"
echo "  Gazebo:         $GZ_PID"
if [ -n "$BRIDGE_PID" ]; then
    echo "  ROS-GZ Bridge:  $BRIDGE_PID"
fi
echo "  Goal Manager:   $GOAL_PID"
echo "  Controller:     $CTRL_PID"
echo ""
echo "💡 Debugging commands:"
echo "  gz topic -l                    # List all topics"
echo "  gz topic -e -t /cmd_vel        # Monitor commands"
echo "  gz topic -e -t /odom           # Monitor odometry"
echo "  gz topic -e -t /scan           # Monitor lidar"
echo ""
echo "Press Ctrl+C to stop all processes"
echo "=================================="

# Trap Ctrl+C untuk kill semua process
if [ -n "$BRIDGE_PID" ]; then
    trap "echo ''; echo '🛑 Stopping all processes...'; kill $GZ_PID $BRIDGE_PID $GOAL_PID $CTRL_PID 2>/dev/null; pkill -f 'gz sim' 2>/dev/null; exit" INT
else
    trap "echo ''; echo '🛑 Stopping all processes...'; kill $GZ_PID $GOAL_PID $CTRL_PID 2>/dev/null; pkill -f 'gz sim' 2>/dev/null; exit" INT
fi

# Wait
wait
