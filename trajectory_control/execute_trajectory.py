import time
import pandas as pd
import sys
import argparse
import math
import os
from datetime import datetime
import numpy as np
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from fairino import Robot

def execute_trajectory(trajectory_file, robot_ip, capture_interval_n, base_data_dir):
    """
    执行轨迹、发送拍照信号并记录关节角度。
    """
    # --- ROS 2 初始化 ---
    rclpy.init()
    node = rclpy.create_node('trajectory_executor_node')
    publisher = node.create_publisher(String, 'capture_signal', 10)
    node.get_logger().info("轨迹执行节点已启动，准备发送拍照信号...")
    # --------------------

    # 创建本次运行的数据存储目录
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_data_dir = os.path.join(base_data_dir, f"run_{timestamp}")
    images_dir = os.path.join(run_data_dir, "images")
    os.makedirs(images_dir, exist_ok=True)
    print(f"数据将保存在: {run_data_dir}")

    # 关节角度记录文件
    joint_angles_file = os.path.join(run_data_dir, "joint_angles.txt")
    with open(joint_angles_file, 'w') as f:
        f.write("image_index,j1,j2,j3,j4,j5,j6\n") # 写入表头

    # 读取轨迹
    print(f"加载轨迹文件: {trajectory_file}")

    # 读取CSV，自动将第一行作为表头
    df = pd.read_csv(trajectory_file, header=0)
    # 将pandas读取的数据彻底展平为一维列表
    flat_list = [item for sublist in df.values.tolist() for item in sublist]
    
    # 验证数据点总数是否为6的倍数
    if len(flat_list) % 6 != 0:
            raise ValueError(f"轨迹文件中的数据点总数 ({len(flat_list)}) 不是6的倍数。")
    
    # 将一维列表重塑为 (N, 6) 的形状
    joint_points_str = [flat_list[i:i+6] for i in range(0, len(flat_list), 6)]
    # 将所有点转换为浮点数
    joint_points = [[float(p) for p in point] for point in joint_points_str]
    print(f"成功加载轨迹点数: {len(joint_points)}")
    print(f"轨迹点示例: {joint_points[:3]} ...")

    

    if not joint_points:
        print("轨迹为空")
        return

    # 连接机器人
    print(f"正在连接机器人 IP: {robot_ip} ...")
    robot = None
    try:
        robot = Robot.RPC(robot_ip)
    except Exception as e:
        print(f"连接失败: {e}")
        return
    
    # 检查起点距离
    ret, current_pos = robot.GetActualJointPosDegree()
    print(f"当前机器人关节位置: {current_pos}")
    if ret != 0:
        print(f"获取机器人位置失败，错误码: {ret}")
        return
    
    start_point = joint_points[0]
    if isinstance(current_pos, tuple):
        current_pos = list(current_pos)
    
    if len(current_pos) < 6 or len(start_point) < 6:
        print("关节数据维度不匹配")
        return

    diff = math.sqrt(sum([(a - b)**2 for a, b in zip(current_pos[:6], start_point[:6])]))
    print(f"当前位置与轨迹起点距离(欧氏): {diff:.4f}")
    input("按回车键继续...")
    if diff > 5.0: # 阈值，单位度，可调整
        print("机器人当前位置距离轨迹起点较远，将自动移动到起点...")
        
        # 准备MoveJ参数
        print(start_point[:6])
        target_pos = np.array(start_point[:6], dtype=np.float32)
        tool = 0
        user = 0
        vel = 20.0
        ovl = 100.0
        blendT = 0.0
        
        # 使用位置参数调用MoveJ，确保兼容性
        ret = robot.MoveJ(joint_pos=target_pos, tool=tool, user=user, vel=vel, ovl=ovl, blendT=blendT)
        
        if ret != 0:
            print(f"自动移动到起点失败，错误码: {ret}")
            return
        print("已移动到轨迹起点。")

    print("准备开始轨迹执行...")
    input("按回车键开始执行轨迹...")
    # 开始伺服模式
    print("开启伺服模式...")
    ret = robot.ServoMoveStart()
    if ret != 0:
        print(f"开启伺服模式失败，错误码: {ret}")
        return

    try:
        print("等待相机节点准备就绪...")
        time.sleep(3) # 等待相机节点启动
        
        print("开始执行轨迹...")
        start_time = time.time()
        
        for i, joints in enumerate(joint_points):
            # 每隔 n 个点，发送拍照指令
            if i % capture_interval_n == 0:
                # 1. 获取当前关节角度
                ret, actual_joints = robot.GetActualJointPosDegree()
                if ret == 0:
                    # 2. 记录关节角度到文件
                    with open(joint_angles_file, 'a') as f:
                        joint_str = ",".join(map(str, actual_joints))
                        f.write(f"{i},{joint_str}\n")
                    
                    # 3. 通过ROS 2发送拍照信号
                    msg = String()
                    msg.data = f"{i},{run_data_dir}" # 消息格式: "索引,保存目录"
                    publisher.publish(msg)
                    node.get_logger().info(f"发送拍照信号: index {i}")
                else:
                    print(f"无法在步骤 {i} 获取关节角度，跳过拍照")

            # 发送伺服指令
            cmd_joints = [float(x) for x in joints]
            ret = robot.ServoJ(joint_pos=cmd_joints, axisPos=[0.0]*6, cmdT=0.008)
            
            if ret != 0:
                print(f"Step {i} ServoJ 错误: {ret}")
            
            time.sleep(0.008)
            
            if i % 100 == 0:
                print(f"执行进度: {i}/{len(joint_points)}", end='\r')
                
        end_time = time.time()
        print(f"\n轨迹执行完毕。耗时: {end_time - start_time:.2f}s")
        
    except KeyboardInterrupt:
        print("\n用户中断执行")
    except Exception as e:
        print(f"\n执行出错: {e}")
    finally:
        # 结束伺服模式
        if robot:
            print("关闭伺服模式...")
            ret = robot.ServoMoveEnd()
            print(f"伺服模式结束状态: {ret}")
        
        # --- ROS 2 关闭 ---
        node.destroy_node()
        rclpy.shutdown()
        # --------------------

def main(args=None):
    # --- 参数配置 ---
    robot_ip = "192.168.58.2"
    
    # 获取当前脚本所在目录，构建绝对路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    trajectory_file = os.path.join(current_dir, "processed_linear_1.csv") 
    
    # --- 修改这里 ---
    # 1. 设置为1，表示每个点都拍照
    capture_interval_n = 20
    
    # 2. 将数据总目录指向一个文件夹，而不是文件
    #    这里我们使用脚本所在目录下的 'collected_data' 文件夹
    base_data_dir = os.path.join(current_dir, "collected_data")

    try:
        execute_trajectory(
            trajectory_file=trajectory_file,
            robot_ip=robot_ip,
            capture_interval_n=capture_interval_n,
            base_data_dir=base_data_dir
        )
    except Exception as e:
        print(f"发生未处理的异常: {e}")

if __name__ == "__main__":
    main()