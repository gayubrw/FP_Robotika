import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan, Image
from rclpy.qos import QoSProfile, ReliabilityPolicy
from cv_bridge import CvBridge # Penghubung ROS Image ke OpenCV
import cv2
import numpy as np

class CleaningRobot(Node):
    def __init__(self):
        super().__init__('robot_pembersih')
        
        # Publisher Gerak
        self.publisher_ = self.create_publisher(Twist, '/cmd_vel', 10)
        
        # Subscriber Lidar (Untuk menghindar)
        qos_policy = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, depth=10)
        self.scan_sub = self.create_subscription(LaserScan, '/scan', self.scan_callback, qos_policy)
        
        # Subscriber Kamera (Untuk mencari kotoran)
        self.cam_sub = self.create_subscription(Image, '/camera', self.camera_callback, qos_policy)
        
        self.bridge = CvBridge()
        
        # Variabel Status
        self.obstacle_detected = False
        self.dirt_detected = False
        self.dirt_center_x = 0
        self.image_width = 640 # Default width

        self.get_logger().info('Robot Pembersih Siap! Mencari warna HIJAU...')

    def scan_callback(self, msg):
        # --- LOGIKA MENGHINDAR (LIDAR) ---
        # Cek area depan selebar 60 derajat
        num_ranges = len(msg.ranges)
        mid_index = num_ranges // 2
        window = 40 
        
        front_ranges = msg.ranges[mid_index-window : mid_index+window]
        valid_ranges = [r for r in front_ranges if r > 0.1 and r < msg.range_max]
        
        if len(valid_ranges) > 0:
            min_dist = min(valid_ranges)
            # Jika ada benda lebih dekat dari 1.0 meter, aktifkan mode menghindar
            if min_dist < 1.0:
                self.obstacle_detected = True
            else:
                self.obstacle_detected = False
        
        self.decide_movement()

    def camera_callback(self, msg):
        # --- LOGIKA PENGLIHATAN (CAMERA) ---
        try:
            # Ubah format ROS Image ke OpenCV
            cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            self.image_width = cv_image.shape[1]
            
            # Ubah ke HSV untuk deteksi warna lebih akurat
            hsv = cv2.cvtColor(cv_image, cv2.COLOR_BGR2HSV)
            
            # Rentang warna HIJAU (Sesuaikan jika warna kotoran berbeda)
            lower_green = np.array([40, 100, 100])
            upper_green = np.array([80, 255, 255])
            
            # Buat Mask (Hanya ambil warna hijau)
            mask = cv2.inRange(hsv, lower_green, upper_green)
            
            # Cari kontur (bentuk objek)
            contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
            
            if len(contours) > 0:
                # Ambil kontur terbesar (objek hijau terdekat/terbesar)
                c = max(contours, key=cv2.contourArea)
                M = cv2.moments(c)
                
                if M['m00'] > 0:
                    # Hitung titik tengah objek (Centroid)
                    cx = int(M['m10'] / M['m00'])
                    self.dirt_center_x = cx
                    self.dirt_detected = True
                    
                    # (Opsional) Gambar lingkaran di target untuk debug
                    # cv2.circle(cv_image, (cx, int(M['m01']/M['m00'])), 10, (0, 0, 255), -1)
            else:
                self.dirt_detected = False
            
            # Tampilkan Window Kamera (Tekan 'q' di window ini tidak akan menutup node, hanya GUI)
            cv2.imshow("Mata Robot", cv_image)
            cv2.waitKey(1)
            
        except Exception as e:
            self.get_logger().error(f'Error Camera: {e}')

    def decide_movement(self):
        cmd = Twist()
        
        # --- LOGIKA UTAMA (BRAIN) ---
        
        # 1. Prioritas TERTINGGI: Keamanan (Menghindar)
        if self.obstacle_detected:
            self.get_logger().warning('Halangan! Menghindar...', once=True)
            cmd.linear.x = 0.0
            cmd.angular.z = 0.5 # Belok Kiri
            
        # 2. Prioritas KEDUA: Kejar Target (Jika lihat kotoran)
        elif self.dirt_detected:
            self.get_logger().info('KOTORAN DITEMUKAN! Mengejar...', once=True)
            
            # Hitung error: Seberapa jauh objek dari tengah layar?
            center_screen = self.image_width / 2
            error = center_screen - self.dirt_center_x
            
            # Proportional Controller sederhana untuk belok
            # Jika error positif (objek di kiri), putar kiri.
            cmd.angular.z = 0.005 * error 
            cmd.linear.x = 0.4 # Maju mendekat
            
        # 3. Prioritas TERAKHIR: Mencari (Wandering)
        else:
            self.get_logger().info('Mencari kotoran...', once=True)
            cmd.linear.x = 0.3
            cmd.angular.z = 0.1 # Maju sambil sedikit berbelok agar area jangkauan luas
            
        self.publisher_.publish(cmd)

def main(args=None):
    rclpy.init(args=args)
    node = CleaningRobot()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
        cv2.destroyAllWindows()

if __name__ == '__main__':
    main()