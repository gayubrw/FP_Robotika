#!/usr/bin/env python3
"""
Vacuum Robot Odometry Node
Adaptasi dari Smart Vacuum Bot odometry.py untuk ROS 2
Menghitung posisi robot berdasarkan differential drive kinematics
"""

import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Quaternion, TransformStamped
from std_msgs.msg import Float32
from tf2_ros import TransformBroadcaster
import math

class VacuumOdometry(Node):
    def __init__(self):
        super().__init__('vacuum_odometry')
        
        # Parameters (sesuaikan dengan vacuum_robot.sdf)
        self.declare_parameter('rate', 50.0)
        self.declare_parameter('ticks_meter', 1000.0)  # Encoder ticks per meter
        self.declare_parameter('base_width', 0.4)  # Jarak antar roda (wheel_separation)
        self.declare_parameter('base_frame_id', 'base_link')
        self.declare_parameter('odom_frame_id', 'odom')
        
        self.rate = self.get_parameter('rate').value
        self.ticks_meter = self.get_parameter('ticks_meter').value
        self.base_width = self.get_parameter('base_width').value
        self.base_frame_id = self.get_parameter('base_frame_id').value
        self.odom_frame_id = self.get_parameter('odom_frame_id').value
        
        # Encoder limits (untuk handle overflow)
        self.encoder_min = -2147483648
        self.encoder_max = 2147483648
        self.encoder_low_wrap = (self.encoder_max - self.encoder_min) * 0.3 + self.encoder_min
        self.encoder_high_wrap = (self.encoder_max - self.encoder_min) * 0.7 + self.encoder_min
        
        # State variables
        self.enc_left = None
        self.enc_right = None
        self.left = 0
        self.right = 0
        self.lmult = 0
        self.rmult = 0
        self.prev_lencoder = 0
        self.prev_rencoder = 0
        
        # Posisi robot (x, y, theta)
        self.x = 0.0
        self.y = 0.0
        self.th = 0.0
        
        # Kecepatan
        self.dx = 0.0
        self.dr = 0.0
        
        self.then = self.get_clock().now()
        
        # Publishers
        self.odom_pub = self.create_publisher(Odometry, '/odom_custom', 10)
        self.tf_broadcaster = TransformBroadcaster(self)
        
        # Subscribers (dari wheel encoder - bisa diganti dengan data dari gazebo)
        self.create_subscription(Float32, '/left_wheel_encoder', self.left_wheel_callback, 10)
        self.create_subscription(Float32, '/right_wheel_encoder', self.right_wheel_callback, 10)
        
        # Timer untuk publish odometry
        self.timer = self.create_timer(1.0 / self.rate, self.update)
        
        self.get_logger().info('Vacuum Odometry Node Started')
        self.get_logger().info(f'Base width: {self.base_width}m, Rate: {self.rate}Hz')

    def left_wheel_callback(self, msg):
        """Handle encoder data dari roda kiri"""
        enc = msg.data
        
        # Handle encoder wrap-around (overflow)
        if enc < self.encoder_low_wrap and self.prev_lencoder > self.encoder_high_wrap:
            self.lmult += 1
        
        if enc > self.encoder_high_wrap and self.prev_lencoder < self.encoder_low_wrap:
            self.lmult -= 1
        
        self.left = 1.0 * (enc + self.lmult * (self.encoder_max - self.encoder_min))
        self.prev_lencoder = enc

    def right_wheel_callback(self, msg):
        """Handle encoder data dari roda kanan"""
        enc = msg.data
        
        # Handle encoder wrap-around
        if enc < self.encoder_low_wrap and self.prev_rencoder > self.encoder_high_wrap:
            self.rmult += 1
        
        if enc > self.encoder_high_wrap and self.prev_rencoder < self.encoder_low_wrap:
            self.rmult -= 1
        
        self.right = 1.0 * (enc + self.rmult * (self.encoder_max - self.encoder_min))
        self.prev_rencoder = enc

    def update(self):
        """
        Update odometry berdasarkan differential drive kinematics
        Ini adalah core logic dari Smart Vacuum Bot
        """
        now = self.get_clock().now()
        elapsed = (now - self.then).nanoseconds / 1e9
        self.then = now
        
        # Hitung jarak yang ditempuh masing-masing roda
        if self.enc_left is None:
            d_left = 0
            d_right = 0
        else:
            d_left = (self.left - self.enc_left) / self.ticks_meter
            d_right = (self.right - self.enc_right) / self.ticks_meter
        
        self.enc_left = self.left
        self.enc_right = self.right
        
        # Differential drive kinematics
        # Jarak rata-rata yang ditempuh
        d = (d_left + d_right) / 2.0
        
        # Perubahan sudut (theta)
        # Untuk roda kecil, ini adalah pendekatan yang valid
        th = (d_right - d_left) / self.base_width
        
        # Hitung kecepatan
        if elapsed > 0:
            self.dx = d / elapsed
            self.dr = th / elapsed
        
        # Update posisi jika robot bergerak
        if d != 0:
            # Hitung perpindahan di koordinat lokal robot
            x = math.cos(th) * d
            y = -math.sin(th) * d
            
            # Transform ke koordinat global
            self.x += (math.cos(self.th) * x - math.sin(self.th) * y)
            self.y += (math.sin(self.th) * x + math.cos(self.th) * y)
        
        if th != 0:
            self.th += th
        
        # Publish odometry
        self.publish_odometry(now)

    def publish_odometry(self, now):
        """Publish Odometry message dan TF transform"""
        
        # Buat quaternion dari theta
        quaternion = Quaternion()
        quaternion.x = 0.0
        quaternion.y = 0.0
        quaternion.z = math.sin(self.th / 2.0)
        quaternion.w = math.cos(self.th / 2.0)
        
        # Publish TF transform
        t = TransformStamped()
        t.header.stamp = now.to_msg()
        t.header.frame_id = self.odom_frame_id
        t.child_frame_id = self.base_frame_id
        t.transform.translation.x = self.x
        t.transform.translation.y = self.y
        t.transform.translation.z = 0.0
        t.transform.rotation = quaternion
        self.tf_broadcaster.sendTransform(t)
        
        # Publish Odometry message
        odom = Odometry()
        odom.header.stamp = now.to_msg()
        odom.header.frame_id = self.odom_frame_id
        odom.child_frame_id = self.base_frame_id
        
        # Posisi
        odom.pose.pose.position.x = self.x
        odom.pose.pose.position.y = self.y
        odom.pose.pose.position.z = 0.0
        odom.pose.pose.orientation = quaternion
        
        # Kecepatan
        odom.twist.twist.linear.x = self.dx
        odom.twist.twist.linear.y = 0.0
        odom.twist.twist.angular.z = self.dr
        
        self.odom_pub.publish(odom)

def main(args=None):
    rclpy.init(args=args)
    node = VacuumOdometry()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
