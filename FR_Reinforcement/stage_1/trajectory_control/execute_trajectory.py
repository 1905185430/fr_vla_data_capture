import time
import pandas as pd
import sys
import argparse
import math

from fairino import Robot

def execute_servo_motion(trajectory_file, robot_ip):
    """
    执行伺服运动
    """
    # 再次检查库是否存在 (如果上面是假的类，这里其实无法区分，但在真实环境如果没有安装会进 ImportError)
    # 这里主要依靠用户的环境
    
    # 读取轨迹
    print(f"加载轨迹文件: {trajectory_file}")
    try:
        df = pd.read_csv(trajectory_file)
        joint_points = df.values.tolist()
    except Exception as e:
        print(f"读取文件失败: {e}")
        return

    if not joint_points:
        print("轨迹为空")
        return

    # 连接机器人
    print(f"正在连接机器人 IP: {robot_ip} ...")
    try:
        robot = Robot.RPC(robot_ip)
    except Exception as e:
        print(f"连接失败: {e}")
        return
    
    # 获取当前位置
    ret, current_pos = robot.GetActualJointPosDegree()
    if ret != 0:
        print(f"获取机器人位置失败，错误码: {ret}")
        return
    
    print(f"机器人当前关节位置: {current_pos}")
    
    # 检查起点距离
    start_point = joint_points[0]
    # 简单的欧氏距离检查 (粗略)
    # 注意: current_pos 可能是 tuple 或 list，确保它是 list
    if isinstance(current_pos, tuple):
        current_pos = list(current_pos)
        
    # 确保维度一致
    if len(current_pos) < 6 or len(start_point) < 6:
        print("关节数据维度不匹配")
        return

    diff = math.sqrt(sum([(a - b)**2 for a, b in zip(current_pos[:6], start_point[:6])]))
    print(f"当前位置与轨迹起点距离(欧氏): {diff:.4f}")
    
    if diff > 5.0: # 阈值，单位度，可调整
        print("警告: 机器人当前位置距离轨迹起点较远！")
        print(f"起点: {start_point}")
        print("建议先手动移动机器人到起点，或使用 MoveJ 移动到起点。")
        confirm = input("是否继续直接执行伺服运动？(y/n): ")
        if confirm.lower() != 'y':
            print("已取消")
            return

    # 开始伺服模式
    print("开启伺服模式...")
    ret = robot.ServoMoveStart()
    if ret != 0:
        print(f"开启伺服模式失败，错误码: {ret}")
        return

    try:
        print("开始执行轨迹...")
        start_time = time.time()
        
        for i, joints in enumerate(joint_points):
            # 确保数据格式正确
            cmd_joints = [float(x) for x in joints]
            
            # 发送伺服指令
            # ServoJ(joint_pos, axisPos, acc, vel, cmdT, filterT, gain)
            # cmdT 默认为 0.008s
            ret = robot.ServoJ(joint_pos=cmd_joints, axisPos=[0.0]*6, cmdT=0.008)
            
            if ret != 0:
                print(f"Step {i} ServoJ 错误: {ret}")
                # 严重错误可能需要退出
                # break 
            
            # 控制循环频率
            # 注意: Windows/Linux 非实时系统 sleep 可能不准
            # 实际应用中可能需要更精确的定时或依赖机器人控制器的缓冲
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
        print("关闭伺服模式...")
        ret = robot.ServoMoveEnd()
        print(f"伺服模式结束状态: {ret}")

if __name__ == "__main__":
    ip = "192.168.58.2"
    traj = "trajectory_control/processed_1.csv"
    
    execute_servo_motion(traj, ip)
