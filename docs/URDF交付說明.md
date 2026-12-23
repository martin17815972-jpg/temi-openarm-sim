# URDF 交付說明

## 模型內容

URDF 包含 temi 底盤、升降柱、OpenArm 左右七軸手臂、原兩指夾爪、中央 D455 與左右手腕 D405。

## 檔案位置

相對於 GitHub 專案根目錄：

```text
ros2_workspace/src/temi_description/
├── urdf/temi_openarm.urdf       主機器人描述
├── meshes/             STL／OBJ 外觀與碰撞網格
├── config/             關節、單位、相機位置與視角來源
├── launch/             ROS 2 描述與 TF 發布入口
├── CMakeLists.txt      ROS 2 模型套件安裝規則
├── package.xml         套件名稱與相依
├── LICENSE             授權檔
└── README.md           此模型套件的使用說明
```

**主檔是 [temi_openarm.urdf](../ros2_workspace/src/temi_description/urdf/temi_openarm.urdf)。** 網格引用 `package://temi_description/meshes/...`，請保留整個 `temi_description/` 套件；可從 [跨模擬器共用包](https://github.com/martin17815972-jpg/temi-openarm-sim/releases/latest/download/temi_openarm_shared.zip) 一次取得。

共用包解壓後為 `temi-openarm-shared/`；模型在 `ros2_workspace/src/temi_description/`，另有 `temi_interfaces` 與 `temi_control` 供對接共用控制程式。它不含 MuJoCo 後端或離線 Python 套件。只需要模型時，取出整個 `temi_description/` 即可。

## 與 MuJoCo 檔案的差別

| 檔案 | 格式與用途 |
|---|---|
| `temi_description/urdf/temi_openarm.urdf` | URDF；共用 link、joint、外觀、碰撞、慣量與限制描述 |
| `temi_mujoco/models/temi.xml` | MJCF；MuJoCo 場景、致動器與引擎設定 |

匯入其他模擬器時使用 URDF；控制與回授設定見 [跨模擬器對接](跨模擬器對接.md)。

## 在 ROS 2 Humble 中單獨使用

已有 Ubuntu 22.04、ROS 2 Humble 與 colcon 時，可以只編譯模型套件：

```bash
sudo apt-get install -y unzip python3-colcon-common-extensions ros-humble-ament-cmake ros-humble-robot-state-publisher ros-humble-launch-ros
mkdir -p ~/temi_urdf_ws/src
mkdir -p ~/temi_projects
unzip ~/temi_openarm_shared.zip -d ~/temi_projects
cp -a ~/temi_projects/temi-openarm-shared/ros2_workspace/src/temi_description ~/temi_urdf_ws/src/
cd ~/temi_urdf_ws
source /opt/ros/humble/setup.bash
colcon build --packages-select temi_description
source install/setup.bash
ros2 launch temi_description description.launch.py use_sim_time:=false
```

最後一行發布 robot_description 與 TF。活動關節的 TF 需要 joint_states；在 RViz 用滑桿調整姿態，可另裝 joint_state_publisher_gui，Fixed Frame 設為 `base_footprint`。

若接手者已經 clone 完整專案，直接使用其中的 `ros2_workspace/src/temi_description` 即可，不必再下載另一份相同模型。

## 匯入條件與模型資料

- 根座標：`base_footprint`；機器人主座標為右手系，X 前、Y 左、Z 上。
- 50 個 links、49 個 joints，其中 29 個活動關節；mesh 引用 573 次，對應 541 個不同網格檔。
- 長度 m、角度 rad、質量 kg、慣量 kg·m²；相機光學框架為 X 右、Y 下、Z 前。
- 網格已有各自的縮放與位置設定，請保留 URDF 內的 scale、origin 與 joint axis，避免重複做毫米／公尺轉換。
- 質量、慣量、碰撞近似與升降限制的來源見 `config/robot_profile.yaml`。部分為模擬設定，不是整機硬體額定資料。
- 相機與支架包含外觀與名義座標；沒有新增附件動態／碰撞或相機影像發布器。

匯入器需支援 `package://` 資源、關節與 mimic 設定；若要求其他資源路徑或碰撞格式，依目標軟體調整。
