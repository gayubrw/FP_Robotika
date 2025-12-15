#!/bin/bash
# Bridge Gazebo topics ke ROS 2 menggunakan ros_gz_bridge

# Check if ros_gz_bridge installed
if ! ros2 pkg list | grep -q ros_gz_bridge; then
    echo "❌ ros_gz_bridge not installed!"
    echo "Install with: sudo apt install ros-jazzy-ros-gz-bridge"
    exit 1
fi

echo "🌉 Starting Gazebo-ROS2 Bridge..."

# Bridge semua topic penting
ros2 run ros_gz_bridge parameter_bridge \
    /cmd_vel@geometry_msgs/msg/Twist@gz.msgs.Twist \
    /odom@nav_msgs/msg/Odometry@gz.msgs.Odometry \
    /scan@sensor_msgs/msg/LaserScan@gz.msgs.LaserScan \
    /camera@sensor_msgs/msg/Image@gz.msgs.Image \
    /goal_pose@geometry_msgs/msg/PoseStamped@gz.msgs.Pose
