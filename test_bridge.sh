#!/bin/bash
# Quick test untuk verify bridge bekerja

echo "🧪 Testing ROS-Gazebo Bridge..."
echo "================================"

# Start Gazebo
echo "1. Starting Gazebo..."
gz sim vacuum_world.sdf -r > /tmp/gz.log 2>&1 &
GZ_PID=$!
sleep 8

# Start Bridge
echo "2. Starting Bridge..."
ros2 run ros_gz_bridge parameter_bridge \
    /cmd_vel@geometry_msgs/msg/Twist[gz.msgs.Twist \
    /odom@nav_msgs/msg/Odometry[gz.msgs.Odometry \
    /scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan \
    /camera@sensor_msgs/msg/Image[gz.msgs.Image > /tmp/bridge.log 2>&1 &
BRIDGE_PID=$!
sleep 3

echo "3. Checking ROS 2 topics..."
ros2 topic list

echo ""
echo "4. Testing /odom (5 seconds)..."
timeout 5 ros2 topic echo /odom --once

echo ""
echo "5. Sending test command..."
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.3}}"

echo ""
echo "================================"
echo "✅ Test complete!"
echo "Kill processes: kill $GZ_PID $BRIDGE_PID"
echo "================================"
