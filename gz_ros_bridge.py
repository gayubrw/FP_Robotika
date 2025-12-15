#!/usr/bin/env python3
"""
ROS-Gazebo Bridge
Bridge antara Gazebo Transport dan ROS 2 topics
Karena Gazebo Sim menggunakan transport sendiri, perlu bridge manual
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, PoseStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan, Image
import subprocess
import time

class SimpleGzBridge(Node):
    def __init__(self):
        super().__init__('gz_ros_bridge')
        
        self.get_logger().info('🌉 Starting Gazebo-ROS2 Bridge...')
        
        # Publishers untuk ROS 2 (dari Gazebo)
        self.odom_pub = self.create_publisher(Odometry, '/odom', 10)
        
        # Subscribers dari ROS 2 (ke Gazebo)
        self.cmd_vel_sub = self.create_subscription(
            Twist, '/cmd_vel', self.cmd_vel_callback, 10
        )
        
        self.get_logger().info('✅ Bridge ready')
        
        # Timer untuk polling Gazebo topics
        self.timer = self.create_timer(0.02, self.bridge_callback)  # 50Hz
        
    def cmd_vel_callback(self, msg):
        """Forward cmd_vel dari ROS 2 ke Gazebo"""
        # ROS 2 sudah subscribe, Gazebo plugin sudah listen
        # Tidak perlu forward manual karena sudah handled oleh diff_drive plugin
        pass
    
    def bridge_callback(self):
        """Poll Gazebo topics dan publish ke ROS 2"""
        # Untuk sementara, odometry sudah di-handle oleh diff_drive plugin
        # yang publish langsung ke /odom
        pass

def main(args=None):
    rclpy.init(args=args)
    node = SimpleGzBridge()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
