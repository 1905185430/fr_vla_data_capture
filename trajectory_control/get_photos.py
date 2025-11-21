import cv2
import os
import time
import numpy as np
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from kyle_robot_toolbox.camera import Gemini335
import threading

class ImageCaptureNode(Node):
    def __init__(self):
        super().__init__('image_capture_node')
        self.subscription = self.create_subscription(
            String,
            'capture_signal',
            self.listener_callback,
            10)
        self.get_logger().info('相机节点已启动，等待拍照信号...')

        # 初始化相机
        try:
            self.camera = Gemini335()
            self.get_logger().info('相机初始化成功')
        except Exception as e:
            self.get_logger().error(f"相机初始化失败: {e}")
            self.camera = None
            # 在这种情况下，节点将无法工作，但允许rclpy正常关闭
        
        # 用于在主循环和回调之间安全地传递最新帧
        self.latest_rgb_frame = None
        self.frame_lock = threading.Lock()

    def listener_callback(self, msg):
        """
        接收到信号后的回调函数，只负责保存图像。
        """
        if not self.camera:
            self.get_logger().warn("相机未就绪，跳过拍照")
            return

        try:
            # 解析消息: "图片索引,图片保存目录"
            parts = msg.data.split(',')
            if len(parts) != 2:
                self.get_logger().error(f"接收到无效消息格式: {msg.data}")
                return
                
            image_index_str, save_dir = parts
            image_index = int(image_index_str)
            
            self.get_logger().info(f'接收到拍照信号，索引: {image_index}, 保存目录: {save_dir}')

            # 确保目录存在
            save_dir_rgb = os.path.join(save_dir, "rgbs")
            os.makedirs(save_dir_rgb, exist_ok=True)

            # 从主循环获取最新帧进行保存
            with self.frame_lock:
                img_bgr = self.latest_rgb_frame

            if img_bgr is not None:
                # 保存RGB图
                rgb_path = os.path.join(save_dir_rgb, f"rgb_{image_index}.png")
                
                cv2.imwrite(rgb_path, img_bgr)
                self.get_logger().info(f"已保存: {rgb_path}")
            else:
                self.get_logger().warn(f"相机在索引 {image_index} 未捕获到有效帧，跳过保存")

        except Exception as e:
            self.get_logger().error(f"处理拍照信号时出错: {e}")

    def capture_and_display_loop(self):
        """
        主循环，用于实时捕获和显示图像，并处理ROS事件。
        """
        cv2.namedWindow("RGB Image", cv2.WINDOW_NORMAL)

        while rclpy.ok():
            # 1. 处理ROS事件（非阻塞）
            rclpy.spin_once(self, timeout_sec=0)

            # 2. 如果相机可用，捕获新帧
            if self.camera:
                img_bgr, _ = self.camera.read() # 只关心RGB图像
                if img_bgr is not None:
                    # 使用锁安全地更新最新帧
                    with self.frame_lock:
                        self.latest_rgb_frame = img_bgr
                    
                    # 显示实时画面
                    cv2.imshow("RGB Image", img_bgr)
                else:
                    self.get_logger().warn("无法从相机读取帧", throttle_duration_sec=5)
            else:
                # 如果相机初始化失败，显示提示信息
                placeholder = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(placeholder, "Camera not available", (50, 240), 
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                cv2.imshow("RGB Image", placeholder)
                time.sleep(1) # 避免在相机不可用时CPU占用过高

            # 3. 刷新窗口并检查退出键
            if cv2.waitKey(1) & 0xFF == ord('q'):
                self.get_logger().info("检测到'q'键按下，正在关闭...")
                break
        
        # 循环结束后，确保资源被释放
        self.destroy_node()

    def destroy_node(self):
        if self.camera:
            self.camera.release()
        cv2.destroyAllWindows()
        self.get_logger().info("相机及OpenCV窗口已释放")
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    image_capture_node = ImageCaptureNode()
    
    try:
        # 启动主循环
        image_capture_node.capture_and_display_loop()
    except KeyboardInterrupt:
        pass
    finally:
        # 确保即使出现异常也能正确关闭
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()