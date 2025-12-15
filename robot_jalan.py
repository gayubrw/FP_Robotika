import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from rclpy.qos import QoSProfile, ReliabilityPolicy
import numpy as np # Kita butuh numpy untuk filter data lebih mudah

class ObstacleAvoidance(Node):
    def __init__(self):
        super().__init__('robot_jalan_otomatis')
        
        self.publisher_ = self.create_publisher(Twist, '/cmd_vel', 10)
        
        qos_policy = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, depth=10)
        self.subscription = self.create_subscription(
            LaserScan,
            '/scan',
            self.listener_callback,
            qos_policy)
            
        self.get_logger().info('Robot Dimulai: Mode Anti-Tabrak Ditingkatkan')

    def listener_callback(self, msg):
        move_cmd = Twist()
        
        # --- PERBAIKAN 1: MEMPERLEBAR SUDUT DETEKSI ---
        # LaserScan biasanya punya array 'ranges'. 
        # Kita ambil index tengah, lalu ambil range yang cukup lebar ke kiri dan kanan.
        # Misal: Total index 640. Tengah = 320. Kita ambil index 250 sampai 390.
        
        num_ranges = len(msg.ranges)
        mid_index = num_ranges // 2
        window_width = 50  # Perlebar jendela deteksi (sebelumnya 10, sekarang 50)
        
        # Ambil potongan data depan (Front Slice)
        # Pastikan index tidak keluar batas array
        start_idx = max(0, mid_index - window_width)
        end_idx = min(num_ranges, mid_index + window_width)
        
        front_ranges = msg.ranges[start_idx : end_idx]
        
        # Filter data: Hilangkan 'inf' dan nilai 0.0 (error bacaan)
        valid_ranges = [r for r in front_ranges if r > 0.1 and r < msg.range_max]
        
        min_distance = float('inf')
        if len(valid_ranges) > 0:
            min_distance = min(valid_ranges)

        # --- PERBAIKAN 2: LOGIKA JARAK YANG LEBIH AMAN ---
        STOP_DISTANCE = 2.0   # Jarak mulai berbelok (diperbesar biar gak nabrak)
        CRITICAL_DISTANCE = 0.6 # Jarak terlalu dekat (harus mundur)

        if min_distance < CRITICAL_DISTANCE:
            # KASUS DARURAT: Terlalu dekat, jangan paksa belok maju, nanti nyerempet.
            # Mundur sedikit sambil putar.
            self.get_logger().error(f'AWAS TABRAKAN! Jarak: {min_distance:.2f}m. Mundur!')
            move_cmd.linear.x = -0.2  # Mundur pelan
            move_cmd.angular.z = 0.5  # Sambil putar
            
        elif min_distance < STOP_DISTANCE:
            # KASUS HALANGAN: Ada benda di depan, belok di tempat.
            self.get_logger().warning(f'Objek terdeteksi ({min_distance:.2f}m). Menghindar...')
            move_cmd.linear.x = 0.0   # Stop maju
            move_cmd.angular.z = 0.8  # Putar ke kiri lebih cepat
            
        else:
            # KASUS AMAN: Jalan lurus
            # self.get_logger().info('Jalan kosong. Maju.', once=True)
            move_cmd.linear.x = 0.6
            move_cmd.angular.z = 0.0
            
        self.publisher_.publish(move_cmd)

def main(args=None):
    rclpy.init(args=args)
    node = ObstacleAvoidance()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        stop_cmd = Twist()
        node.publisher_.publish(stop_cmd)
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()