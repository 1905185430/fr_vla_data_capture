import pandas as pd
import numpy as np
import argparse
import os

def interpolate_linear(input_file, output_file, points_to_insert):
    """
    读取轨迹CSV文件，并在线性插值（平均法）的基础上填充路径点。

    Args:
        input_file (str): 包含稀疏路径点的输入CSV文件。
        output_file (str): 保存密集路径点的输出CSV文件。
        points_to_insert (int): 在每两个原始点之间要插入的新点的数量。
    """
    if not os.path.exists(input_file):
        print(f"错误: 文件 {input_file} 不存在")
        return

    print(f"正在处理: {input_file}")
    # 读取CSV文件，假设第一行为表头
    df = pd.read_csv(input_file)
    original_points = df.values
    
    if len(original_points) < 2:
        print("数据点少于2个，无法进行插值。")
        df.to_csv(output_file, index=False)
        return

    # 创建一个新的列表来存储完整的轨迹
    new_trajectory = []
    
    # 遍历原始路径点（除了最后一个点）
    for i in range(len(original_points) - 1):
        p_start = original_points[i]
        p_end = original_points[i+1]
        
        # 使用 np.linspace 在起始点和结束点之间生成均匀间隔的点
        # 总点数 = 2 (起始点+结束点) + points_to_insert
        # 我们只取前面的部分，不包括结束点，以避免在下一次循环中重复添加
        interpolated_segment = np.linspace(p_start, p_end, num=points_to_insert + 2, endpoint=True)
        new_trajectory.extend(interpolated_segment[:-1])

    # 添加最后一个原始点
    new_trajectory.append(original_points[-1])
    
    # 将新轨迹转换为DataFrame并保存
    output_df = pd.DataFrame(new_trajectory, columns=df.columns)
    
    # 直接保存角度制数据
    output_df.to_csv(output_file, index=False)
    
    print("处理完成。")
    print(f"原始点数: {len(original_points)}")
    print(f"每两点间插入点数: {points_to_insert}")
    print(f"插值后总点数: {len(output_df)}")
    print(f"结果已保存至: {output_file} (单位：角度)")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="使用平均法（线性插值）填充轨迹点")
    parser.add_argument("--input", type=str, default="1.csv", help="输入轨迹的CSV文件路径")
    parser.add_argument("--output", type=str, default="processed_linear_1.csv", help="输出插值后轨迹的CSV文件路径")
    parser.add_argument("--points", type=int, default=10, help="在每两个原始点之间插入的点数")
    
    args = parser.parse_args()
    
    interpolate_linear(args.input, args.output, args.points)