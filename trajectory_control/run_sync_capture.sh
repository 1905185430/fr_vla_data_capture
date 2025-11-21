#!/bin/bash

# 脚本说明:
# 此脚本用于自动化启动数据采集流程。
# 它会打开两个新的终端窗口：
# 1. 一个用于运行相机节点 (get_photos.py)，负责监听和拍照。
# 2. 另一个用于运行机械臂控制节点 (execute_trajectory.py)，负责运动和发送信号。

# 获取脚本文件自身的绝对路径
SCRIPT_PATH=$(readlink -f "$0")
# 获取脚本所在的目录
SCRIPT_DIR=$(dirname "$SCRIPT_PATH")
# 假设项目根目录是脚本所在目录的上两级
PROJECT_ROOT=$(dirname "$(dirname "$SCRIPT_DIR")")

# 定义两个Python脚本的绝对路径
CAMERA_SCRIPT="$PROJECT_ROOT/eye/get_photos/get_photos.py"
ROBOT_SCRIPT="$PROJECT_ROOT/eye/trajectory_control/execute_trajectory.py"

echo "将要启动相机和机械臂节点..."
echo "相机节点路径: $CAMERA_SCRIPT"
echo "机械臂节点路径: $ROBOT_SCRIPT"
echo "--------------------------------------------------"

# 检查脚本文件是否存在
if [ ! -f "$CAMERA_SCRIPT" ]; then
    echo "错误: 相机脚本未找到: $CAMERA_SCRIPT"
    exit 1
fi

if [ ! -f "$ROBOT_SCRIPT" ]; then
    echo "错误: 机械臂脚本未找到: $ROBOT_SCRIPT"
    exit 1
fi

# 定义Conda环境名称
CONDA_BASE_PATH="$HOME/anaconda3"
CONDA_ENV_NAME="camera"
CONDA_SH_PATH="$CONDA_BASE_PATH/etc/profile.d/conda.sh"
# --------------------

# 检查conda.sh是否存在
if [ ! -f "$CONDA_SH_PATH" ]; then
    echo "错误: 找不到Conda配置文件: $CONDA_SH_PATH"
    echo "请检查脚本中的 CONDA_BASE_PATH 变量是否设置正确。"
    exit 1
fi

# 在新的终端中启动相机节点
# 'bash -c "..."' : 在新的bash shell中执行命令
# 'exec bash' : 确保在python脚本结束后终端不会立即关闭，方便查看日志
gnome-terminal -- bash -c "echo '*** 正在启动相机节点... ***'; echo '激活Conda环境: $CONDA_ENV_NAME'; conda activate $CONDA_ENV_NAME && python3 $CAMERA_SCRIPT; exec bash"

# 等待几秒钟，确保相机节点已经成功启动并初始化
echo "等待3秒，让相机节点充分初始化..."
sleep 3

# 在另一个新的终端中启动机械臂控制节点
gnome-terminal -- bash -c "echo '*** 正在启动机械臂控制节点... ***'; echo '激活Conda环境: $CONDA_ENV_NAME'; conda activate $CONDA_ENV_NAME && python3 $ROBOT_SCRIPT; exec bash"

echo "两个节点已在新的终端窗口中启动。"
echo "请查看新打开的终端窗口以获取详细日志。"

#chmod +x /home/xuan/dianrobot/wjx/run_sync_capture.sh
# ./home/xuan/dianrobot/wjx/run_sync_capture.sh
