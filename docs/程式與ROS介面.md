# 程式與 ROS 介面

## 套件分工

| 套件 | 內容 |
|---|---|
| temi_description | 共用 URDF、網格、關節／座標／單位／相機參數，不依賴 MuJoCo |
| temi_interfaces | 任務與升降 Action、模式及停止 Service、狀態 Message |
| temi_control | 指令協調、任務、方向鍵、標準控制器轉接 |
| temi_mujoco | MuJoCo MJCF、原生致動器設定、後端啟動 |
| temi_mujoco_plugins | 實際底盤、被動關節與接觸回授，不自行執行控制迴路 |

測試包有上述五個套件；共用包只有前三個套件。以下 MuJoCo 路徑與後端說明只適用測試包，目標引擎的工作見 [跨模擬器對接](跨模擬器對接.md)。

控制路徑：任務／手動命令 → coordinator → controller_adapter → controller_manager → 標準控制器 → mujoco_ros2_control → MuJoCo。

19 組命令介面涵蓋 14 個手臂關節、2 個主夾爪指、升降與2個驅動輪。公開 joint_states 包含 29 個量測關節；URDF 有 50 links，包含新增的六個相機固定框架。MuJoCo 的 30 個 joint 額外包含自由底盤 joint，不等同 ROS 的標量關節數。

## 對外介面

完整清單以 `src/temi_control/config/interface_contract.yaml` 與 `src/temi_interfaces/` 為準。

測試包的實際操作見 [操作指南第 7 節](https://github.com/martin17815972-jpg/temi-openarm-sim/blob/main/docs/操作指南.md#7-控制手臂升降與完整任務)；共用包先依根目錄 README 完成後端對接。方向鍵面板只控制底盤；自訂手臂軌跡透過公開的 `arms/follow_joint_trajectory` 送出。

| 介面 | 型別／用途 |
|---|---|
| `mission/run` | temi_interfaces/action/RunMission；導航、升降、手臂、回原位 |
| `lift/move` | temi_interfaces/action/MoveLift；升降位置指令，m |
| `arms/follow_joint_trajectory` | control_msgs/action/FollowJointTrajectory；控制權代理後轉送真正的 JTC |
| `control/set_mode` | temi_interfaces/srv/SetMode；manual／auto |
| `control/stop` | temi_interfaces/srv/Stop；停止與故障清除 |
| `lift/check` | temi_interfaces/srv/CheckLift；送出前檢查升降要求 |
| `teleop/cmd_vel` | geometry_msgs/msg/Twist；manual 模式底盤命令 |
| `joint_states` | sensor_msgs/msg/JointState；位置、速度回授 |
| `temi/odom` | nav_msgs/msg/Odometry；實際底盤位置 |
| `robot/status` | temi_interfaces/msg/RobotStatus；ready、控制權、故障 |
| `control/events` | temi_interfaces/msg/CommandEvent；以 request_id 對應結果及拒絕原因 |
| `clock`、`tf`、`tf_static` | 模擬時間及完整機器人座標樹 |

角度 rad、長度 m、時間 s。任務 x/y 是 odom 的絕對目標。升降零點是模型參考位置，負值向下。升降範圍 -0.170～+0.008 m；速度等設定在 `settings.yaml`。

六組標準控制器：joint_state_broadcaster、arms_controller、left_gripper_controller、right_gripper_controller、lift_controller、base_controller。雙臂／夾爪／升降使用 JointTrajectoryController，底盤使用 DiffDriveController。

使用 ROS CLI 前，進入 `ros2_workspace`：

```bash
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=80 ROS_LOCALHOST_ONLY=1
ros2 action list -t
ros2 service list -t
ros2 topic echo /robot/status --once
ros2 control list_controllers
ros2 interface show temi_interfaces/action/RunMission
```

上面 `install/setup.bash` 用於測試包；共用包改成 `source install_common/setup.bash`。查控制器或執行動作前，必須先啟動已對接的後端與共用控制層。

預設 domain 為 80。可在每個使用 `run.sh` 的終端設定相同的 `AMR_DOMAIN_ID`；原生 ROS CLI 則設定相同的 `ROS_DOMAIN_ID`。預設只允許本機通訊。同一台電腦的不同終端可直接連線；跨電腦通訊需另設 `TEMI_LOCALHOST_ONLY=0` 並處理 DDS 網路設定。

## 共用層與移植

```bash
bash install.sh --common --system
bash run_common.sh description
bash verify_common.sh
```

description 入口發布描述與 TF；活動關節仍需其他程式提供 joint_states。如果已有相容 ros2_control 後端和六組控制器，可用 `bash run_common.sh control mode:=auto` 啟動上層控制。

換 Gazebo、Isaac Sim 或實機時，保留共用名稱、SI 單位、Action／Service、時鐘與回授語意，替換 SystemInterface 及 telemetry。需要提供實際底盤 odom、被動關節和接觸資料；只匯入外觀不代表控制已接通。已驗收的模擬後端為 MuJoCo。

URDF 參數來源在 `robot_profile.yaml`，控制器在 `controllers.yaml`，後端增益與理想重力補償在 `temi_mujoco/config/backend.yaml`。目前用於控制流程模擬，不能直接用結果推算實機推力或制動性能。LiDAR 目前只有幾何與碰撞模型，沒有掃描發布器。

標準控制器的概念與範例可參考 [ros2_control Humble 文件](https://control.ros.org/humble/doc/ros2_control_demos/doc/index.html)。
