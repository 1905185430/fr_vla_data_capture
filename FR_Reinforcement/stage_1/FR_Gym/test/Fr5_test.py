'''
 @Author: Prince Wang 
 @Date: 2024-02-22 
 @Last Modified by:   Prince Wang 
 @Last Modified time: 2023-10-24 23:04:04 
'''
import sys
import os
from pathlib import Path
import csv

import numpy as np
from scipy.spatial.transform import Rotation as R

# 将项目相关路径按相对于本文件的位置插入 sys.path，便于跨平台运行
# 当前文件: stage_1/FR_Gym/test/Fr5_test.py
# BASE_DIR -> stage_1
BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR / "utils"))
sys.path.insert(0, str(BASE_DIR / "FR_Gym"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from stable_baselines3 import A2C, PPO, DDPG, TD3

from Fr5_env import FR5_Env
import time
from arguments import get_args

if __name__ == '__main__':
    args, kwargs = get_args()
    env = FR5_Env(gui=True)
    env.render()
    # 使用相对路径加载模型（相对于 stage_1 目录）
    model_path = BASE_DIR / "best_model.zip"
    if not model_path.exists():
        raise FileNotFoundError(f"模型文件未找到: {model_path}\n请将模型放到 stage_1/best_model.zip，或修改路径以指向正确位置。")
    model = PPO.load(str(model_path))
    # model = TD3.load("F:\\Pycharm_project\\RL\\models\\TD3\\TD3-run-eposide270.zip")
    # model = DDPG.load("F:\\Pycharm_project\\RL\\models\\DDPG\\DDPG-run-eposide282.zip")
    # model = DDPG.load(r"D:\postgraduate\project\FR_Reinforcement_all_in\FR5_Reinforcement-learning\models\PPO\0221-120301\best_model.zip")
    
    # 创建用于保存成功路径点的目录
    SUCCESS_PATH_DIR = BASE_DIR / "success_path_points"
    SUCCESS_PATH_DIR.mkdir(exist_ok=True)
    
    success_num = 0  # 成功次数
    max_successes = 10 # 目标成功次数
    trial_count = 0 # 总尝试次数

    print(f"将收集 {max_successes} 次成功的轨迹...")

    while success_num < max_successes:
        trial_count += 1
        print(f"\n--- 开始第 {trial_count} 次尝试 (已成功: {success_num}/{max_successes}) ---")
        state, _ = env.reset()
        done = False
        score = 0
        step = 0
        
        # 获取初始关节角度并存储（转换为角度制）
        initial_angles_rad = env.get_joint_angles()
        initial_angles_deg = np.rad2deg(initial_angles_rad)
        all_joint_angles = [initial_angles_deg]

        while not done:
            step += 1
            action, _ = model.predict(observation=state, deterministic=True)
            state, reward, done, _, info = env.step(action=action)
            
            # 获取并存储当前关节角度（转换为角度制）
            current_angles_rad = env.get_joint_angles()
            current_angles_deg = np.rad2deg(current_angles_rad)
            all_joint_angles.append(current_angles_deg)
            score += reward

        print(f"尝试结束. 奖励: {score}, 是否成功: {info.get('is_success', False)}")

        if info.get('is_success', False):
            success_num += 1
            
            # 将成功的关节角度序列保存到CSV文件
            file_path = SUCCESS_PATH_DIR / f"{success_num}.csv"
            with open(file_path, 'w', newline='') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6'])
                writer.writerows(all_joint_angles)
            print(f"成功! 轨迹已保存到: {file_path}")

    print(f"\n成功收集了 {max_successes} 次轨迹。总共尝试了 {trial_count} 次。")
    env.close()
