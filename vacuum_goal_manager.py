#!/usr/bin/env python3
"""
Vacuum Goal Manager
Adaptasi dari Smart Vacuum Bot Goals.cpp untuk ROS 2
Mengelola waypoint dan goal sequencing untuk coverage cleaning
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Odometry
from std_msgs.msg import String
import math

class GoalManager(Node):
    def __init__(self):
        super().__init__('vacuum_goal_manager')
        
        # Define waypoints untuk coverage cleaning
        # Format: [x, y, theta_degrees]
        # Desain pola pembersihan seperti Smart Vacuum Bot
        self.goal_points = [
            [1.0, 1.0, 0],      # Kanan depan
            [3.0, 1.0, 0],      # Kanan jauh
            [3.0, -1.0, -90],   # Kanan belakang
            [1.0, -1.0, 180],   # Tengah belakang
            [-1.0, -1.0, 180],  # Kiri belakang
            [-1.0, 1.0, 90],    # Kiri depan
            [0.0, 0.0, 0]       # Kembali ke origin
        ]
        
        self.current_goal_index = 0
        self.goal_reached_threshold = 0.5  # meter
        self.current_pose = None
        self.goal_sent = False
        
        # Publishers
        self.goal_pub = self.create_publisher(PoseStamped, '/goal_pose', 10)
        self.status_pub = self.create_publisher(String, '/cleaning_status', 10)
        
        # Subscribers
        # PENTING: Gunakan QoS yang compatible dengan Gazebo
        from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy, DurabilityPolicy
        
        # QoS untuk Gazebo Sim topics
        qos_gazebo = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.VOLATILE,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )
        
        self.create_subscription(Odometry, '/odom', self.odom_callback, qos_gazebo)
        
        # Timer untuk check goal status
        self.timer = self.create_timer(0.5, self.check_goal_status)
        
        self.get_logger().info('Goal Manager Started')
        self.get_logger().info(f'Total waypoints: {len(self.goal_points)}')
        
        # Send first goal setelah delay
        self.create_timer(2.0, self.send_next_goal)

    def odom_callback(self, msg):
        """Update posisi robot saat ini"""
        self.current_pose = msg.pose.pose
        # Debug: Print position untuk verify callback dipanggil
        if self.current_goal_index == 0:  # Hanya print untuk goal pertama
            self.get_logger().info(
                f'Odom received: x={self.current_pose.position.x:.2f}, y={self.current_pose.position.y:.2f}',
                throttle_duration_sec=2.0
            )

    def send_next_goal(self):
        """
        Kirim goal berikutnya dalam sequence
        Ini adalah adaptasi dari Cleaner::Clean_Room() di Smart Vacuum Bot
        """
        if self.current_goal_index >= len(self.goal_points):
            self.get_logger().info('🎉 All goals completed! Cleaning finished.')
            status_msg = String()
            status_msg.data = 'COMPLETED'
            self.status_pub.publish(status_msg)
            return
        
        # Ambil goal point berikutnya
        next_goal = self.goal_points[self.current_goal_index]
        x, y, theta_deg = next_goal
        
        # Convert theta dari derajat ke radian
        theta_rad = math.radians(theta_deg)
        
        # Buat PoseStamped message
        goal_msg = PoseStamped()
        goal_msg.header.stamp = self.get_clock().now().to_msg()
        goal_msg.header.frame_id = 'odom'
        
        # Set posisi
        goal_msg.pose.position.x = x
        goal_msg.pose.position.y = y
        goal_msg.pose.position.z = 0.0
        
        # Set orientasi (quaternion dari yaw)
        goal_msg.pose.orientation.x = 0.0
        goal_msg.pose.orientation.y = 0.0
        goal_msg.pose.orientation.z = math.sin(theta_rad / 2.0)
        goal_msg.pose.orientation.w = math.cos(theta_rad / 2.0)
        
        # Publish goal
        self.goal_pub.publish(goal_msg)
        self.goal_sent = True
        
        self.get_logger().info(f'📍 Goal {self.current_goal_index + 1}/{len(self.goal_points)}: ({x:.2f}, {y:.2f}, {theta_deg}°)')
        
        # Publish status
        status_msg = String()
        status_msg.data = f'NAVIGATING_TO_GOAL_{self.current_goal_index + 1}'
        self.status_pub.publish(status_msg)

    def check_goal_status(self):
        """
        Check apakah robot sudah mencapai goal
        Mirip dengan waitForResult() di Smart Vacuum Bot
        """
        if not self.goal_sent or self.current_pose is None:
            return
        
        # Hitung jarak ke goal
        current_goal = self.goal_points[self.current_goal_index]
        goal_x, goal_y, _ = current_goal
        
        robot_x = self.current_pose.position.x
        robot_y = self.current_pose.position.y
        
        distance = math.sqrt((goal_x - robot_x)**2 + (goal_y - robot_y)**2)
        
        # Check apakah sudah sampai
        if distance < self.goal_reached_threshold:
            self.get_logger().info(f'✅ Goal {self.current_goal_index + 1} reached!')
            
            # Pindah ke goal berikutnya
            self.current_goal_index += 1
            self.goal_sent = False
            
            # Kirim goal berikutnya setelah delay singkat
            self.create_timer(1.0, self.send_next_goal)

    def get_current_goal(self):
        """Return current goal untuk digunakan oleh node lain"""
        if self.current_goal_index < len(self.goal_points):
            return self.goal_points[self.current_goal_index]
        return None

def main(args=None):
    rclpy.init(args=args)
    node = GoalManager()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
