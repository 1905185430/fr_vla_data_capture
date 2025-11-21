import pandas as pd
import numpy as np
from scipy.interpolate import CubicSpline
import os
import argparse

def preprocess_trajectory(input_file, output_file, time_per_step=0.05, servo_dt=0.008):
    """
    读取关节角度CSV文件，并进行插值以适配伺服运动周期。
    
    Args:
        input_file (str): 输入CSV文件路径
        output_file (str): 输出CSV文件路径
        time_per_step (float): 输入CSV中每一步假设的时间间隔(秒)。需要根据实际录制或规划的频率调整。
        servo_dt (float): 伺服指令周期(秒)，默认0.008s (8ms)。
    """
    if not os.path.exists(input_file):
        print(f"错误: 文件 {input_file} 不存在")
        return

    print(f"正在处理: {input_file}")
    # 读取CSV
    # 假设格式: 步骤,关节1角度,关节2角度,关节3角度,关节4角度,关节5角度,关节6角度
    df = pd.read_csv(input_file)
    
    # 获取关节角度数据 (假设在第2到第7列)
    # 这里的列索引可能需要根据实际CSV微调，这里假设是 index 1-6 (0-based)
    joint_data = df.iloc[:, 1:7].values
    n_points = len(joint_data)
    
    if n_points < 2:
        print("数据点太少，无法插值")
        return

    # 创建输入数据的时间轴
    # 假设点之间是等间距的
    input_time = np.linspace(0, (n_points - 1) * time_per_step, n_points)
    
    # 创建目标伺服时间轴
    total_time = input_time[-1]
    target_time = np.arange(0, total_time, servo_dt)
    
    # 使用三次样条插值 (Cubic Spline) 保证平滑
    cs = CubicSpline(input_time, joint_data, axis=0)
    interpolated_joints = cs(target_time)
    
    # 保存处理后的数据
    output_df = pd.DataFrame(interpolated_joints, columns=['j1', 'j2', 'j3', 'j4', 'j5', 'j6'])
    output_df.to_csv(output_file, index=False)
    print(f"处理完成。")
    print(f"原始点数: {n_points}, 插值后点数: {len(output_df)}")
    print(f"总时长: {total_time:.2f}s, 伺服周期: {servo_dt}s")
    print(f"结果已保存至: {output_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="轨迹预处理程序")
    parser.add_argument("--input", type=str, default="../success_path_points/1.csv", help="输入CSV文件路径")
    parser.add_argument("--output", type=str, default="processed_trajectory.csv", help="输出CSV文件路径")
    parser.add_argument("--dt", type=float, default=0.1, help="输入路径点之间的时间间隔(秒)")
    
    args = parser.parse_args()
    
    preprocess_trajectory(args.input, args.output, time_per_step=args.dt)
