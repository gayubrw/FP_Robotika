#!/usr/bin/env python3
"""
Vacuum Controller - Main Brain
Menggabungkan:
1. Vision-based dirt detection (dari kode Anda)
2. Obstacle avoidance (dari kode Anda + Smart Vacuum Bot)
3. Goal-based navigation (dari Smart Vacuum Bot)

Behavior Priority:
1. SAFETY: Obstacle avoidance (tertinggi)
2. TASK: Dirt cleaning (jika terdeteksi)
3. NAVIGATION: Go to waypoint (default)
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, PoseStamped
from sensor_msgs.msg import LaserScan, Image
from nav_msgs.msg import Odometry
from std_msgs.msg import String
from rclpy.qos import QoSProfile, ReliabilityPolicy
from cv_bridge import CvBridge
import cv2
import numpy as np
import math

class VacuumController(Node):
    def __init__(self):
        super().__init__('vacuum_controller')
        
        # QoS Profile untuk sensor
        qos_policy = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, depth=10)
        
        # QoS untuk Gazebo Sim (RELIABLE untuk odometry)
        from rclpy.qos import HistoryPolicy, DurabilityPolicy
        qos_gazebo = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.VOLATILE,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )
        
        # Publishers
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        
        # Subscribers
        self.create_subscription(LaserScan, '/scan', self.scan_callback, qos_policy)
        self.create_subscription(Image, '/camera', self.camera_callback, qos_policy)
        self.create_subscription(PoseStamped, '/goal_pose', self.goal_callback, 10)
        self.create_subscription(Odometry, '/odom', self.odom_callback, qos_gazebo)  # PERBAIKAN
        self.create_subscription(String, '/cleaning_status', self.status_callback, 10)
        
        self.bridge = CvBridge()
        
        # State variables
        self.obstacle_detected = False
        self.obstacle_distance = float('inf')
        self.dirt_detected = False
        self.dirt_center_x = 0
        self.dirt_area = 0
        self.image_width = 640
        
        self.current_goal = None
        self.current_pose = None
        self.cleaning_status = 'IDLE'
        
        # Control parameters
        self.MAX_LINEAR_SPEED = 0.5
        self.MAX_ANGULAR_SPEED = 1.0
        self.CRITICAL_DISTANCE = 0.4  # Terlalu dekat, mundur!
        self.SAFE_DISTANCE = 0.8      # Mulai belok
        self.DIRT_APPROACH_DISTANCE = 0.3  # Jarak berhenti saat mendekat kotoran
        
        # Timer untuk control loop
        self.create_timer(0.1, self.control_loop)  # 10Hz
        
        self.get_logger().info('🤖 Vacuum Controller Started!')
        self.get_logger().info('Behavior Priority: Safety > Cleaning > Navigation')

    def scan_callback(self, msg):
        """Process Lidar data untuk obstacle detection"""
        num_ranges = len(msg.ranges)
        mid_index = num_ranges // 2
        window = 60  # Sudut deteksi lebih lebar (120 derajat)
        
        start_idx = max(0, mid_index - window)
        end_idx = min(num_ranges, mid_index + window)
        
        front_ranges = msg.ranges[start_idx:end_idx]
        valid_ranges = [r for r in front_ranges if 0.1 < r < msg.range_max]
        
        if valid_ranges:
            self.obstacle_distance = min(valid_ranges)
            
            # Multi-level threat assessment
            if self.obstacle_distance < self.SAFE_DISTANCE:
                self.obstacle_detected = True
            else:
                self.obstacle_detected = False
        else:
            self.obstacle_detected = False
            self.obstacle_distance = float('inf')

    def camera_callback(self, msg):
        """
        Vision-based dirt detection
        Deteksi warna HIJAU sebagai target kotoran
        """
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            self.image_width = cv_image.shape[1]
            
            # Convert ke HSV untuk deteksi warna
            hsv = cv2.cvtColor(cv_image, cv2.COLOR_BGR2HSV)
            
            # Range warna HIJAU (sesuaikan dengan model dirt di world)
            lower_green = np.array([35, 100, 100])
            upper_green = np.array([85, 255, 255])
            
            # Buat mask
            mask = cv2.inRange(hsv, lower_green, upper_green)
            
            # Cari kontur
            contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
            
            if contours:
                # Ambil kontur terbesar
                c = max(contours, key=cv2.contourArea)
                area = cv2.contourArea(c)
                
                # Filter noise (area terlalu kecil)
                if area > 500:  # pixel threshold
                    M = cv2.moments(c)
                    
                    if M['m00'] > 0:
                        # Hitung centroid
                        cx = int(M['m10'] / M['m00'])
                        cy = int(M['m01'] / M['m00'])
                        
                        self.dirt_center_x = cx
                        self.dirt_area = area
                        self.dirt_detected = True
                        
                        # Visualisasi
                        cv2.circle(cv_image, (cx, cy), 10, (0, 0, 255), -1)
                        cv2.putText(cv_image, f'DIRT: {area:.0f}px', (cx-50, cy-20),
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                else:
                    self.dirt_detected = False
            else:
                self.dirt_detected = False
            
            # Display
            cv2.imshow("Vacuum Camera View", cv_image)
            cv2.imshow("Green Detection Mask", mask)
            cv2.waitKey(1)
            
        except Exception as e:
            self.get_logger().error(f'Camera error: {e}')

    def goal_callback(self, msg):
        """Terima goal dari Goal Manager"""
        self.current_goal = msg

    def odom_callback(self, msg):
        """Update posisi robot"""
        self.current_pose = msg.pose.pose

    def status_callback(self, msg):
        """Update cleaning status"""
        self.cleaning_status = msg.data

    def control_loop(self):
        """
        MAIN CONTROL LOGIC
        Behavior tree dengan prioritas:
        1. Safety (obstacle avoidance) - TERTINGGI
        2. Task (dirt cleaning) - MENENGAH
        3. Navigation (waypoint) - TERENDAH
        """
        cmd = Twist()
        
        # ========== PRIORITY 1: SAFETY (Obstacle Avoidance) ==========
        if self.obstacle_detected:
            if self.obstacle_distance < self.CRITICAL_DISTANCE:
                # KRITIS! Terlalu dekat, mundur!
                self.get_logger().warning(f'⚠️ CRITICAL! Obstacle {self.obstacle_distance:.2f}m - BACKING UP', throttle_duration_sec=1.0)
                cmd.linear.x = -0.2
                cmd.angular.z = 0.6
                
            else:
                # Ada obstacle, belok di tempat
                self.get_logger().info(f'⚠️ Obstacle detected ({self.obstacle_distance:.2f}m) - Avoiding', throttle_duration_sec=1.0)
                cmd.linear.x = 0.0
                cmd.angular.z = 0.5
        
        # ========== PRIORITY 2: TASK (Dirt Cleaning) ==========
        elif self.dirt_detected:
            # Hitung seberapa besar kotoran (estimasi jarak)
            # Semakin besar area, semakin dekat
            if self.dirt_area > 20000:  # Sudah sangat dekat
                self.get_logger().info('🧹 Cleaning dirt! Stopping...', throttle_duration_sec=1.0)
                cmd.linear.x = 0.0
                cmd.angular.z = 0.0
                
            else:
                # Kejar kotoran dengan P-controller
                center_screen = self.image_width / 2.0
                error = center_screen - self.dirt_center_x
                
                # Proportional controller untuk centering
                angular_vel = 0.004 * error
                angular_vel = max(-self.MAX_ANGULAR_SPEED, min(self.MAX_ANGULAR_SPEED, angular_vel))
                
                cmd.linear.x = 0.3
                cmd.angular.z = angular_vel
                
                self.get_logger().info(f'🎯 Pursuing dirt! Area: {self.dirt_area:.0f}px', throttle_duration_sec=1.0)
        
        # ========== PRIORITY 3: NAVIGATION (Goal-based) ==========
        elif self.current_goal is not None and self.current_pose is not None:
            # Navigate ke waypoint (Smart Vacuum Bot style)
            goal_x = self.current_goal.pose.position.x
            goal_y = self.current_goal.pose.position.y
            
            robot_x = self.current_pose.position.x
            robot_y = self.current_pose.position.y
            
            # Hitung jarak dan sudut ke goal
            dx = goal_x - robot_x
            dy = goal_y - robot_y
            distance = math.sqrt(dx**2 + dy**2)
            angle_to_goal = math.atan2(dy, dx)
            
            # Dapatkan orientasi robot saat ini (dari quaternion)
            q = self.current_pose.orientation
            siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
            cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
            current_yaw = math.atan2(siny_cosp, cosy_cosp)
            
            # Error sudut
            angle_error = angle_to_goal - current_yaw
            # Normalize ke [-pi, pi]
            while angle_error > math.pi:
                angle_error -= 2 * math.pi
            while angle_error < -math.pi:
                angle_error += 2 * math.pi
            
            # Control logic
            if distance > 0.3:  # Belum sampai goal
                # Jika sudut error besar, putar dulu
                if abs(angle_error) > 0.3:  # ~17 derajat
                    cmd.linear.x = 0.1
                    cmd.angular.z = 0.8 * angle_error
                else:
                    # Sudah menghadap goal, maju
                    cmd.linear.x = min(0.4, distance * 0.5)
                    cmd.angular.z = 0.5 * angle_error
                
                self.get_logger().info(f'🚗 Navigating to goal: {distance:.2f}m away', throttle_duration_sec=1.0)
            else:
                # Sudah dekat, stop
                cmd.linear.x = 0.0
                cmd.angular.z = 0.0
        
        # ========== DEFAULT: SEARCH MODE (Wandering) ==========
        else:
            # Jika tidak ada goal dan tidak ada kotoran, jalan random
            self.get_logger().info('🔍 Searching...', throttle_duration_sec=2.0)
            cmd.linear.x = 0.2
            cmd.angular.z = 0.15
        
        # Limit velocities
        cmd.linear.x = max(-self.MAX_LINEAR_SPEED, min(self.MAX_LINEAR_SPEED, cmd.linear.x))
        cmd.angular.z = max(-self.MAX_ANGULAR_SPEED, min(self.MAX_ANGULAR_SPEED, cmd.angular.z))
        
        # Publish command
        self.cmd_vel_pub.publish(cmd)

def main(args=None):
    rclpy.init(args=args)
    node = VacuumController()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # Stop robot
        stop_cmd = Twist()
        node.cmd_vel_pub.publish(stop_cmd)
        
        node.destroy_node()
        rclpy.shutdown()
        cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
