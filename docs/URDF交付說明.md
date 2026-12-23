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

## 目前保留的模擬設定

- `meshes/` 保留本版完整資產目錄，含 28 個主 URDF 未引用的舊版／留存網格；這不代表漏掛零件。精簡交付包前須另核對其他設定與驗證場景，不能直接從完整專案刪除。
- `openarm_left_joint6` 速度上限為 0.35 rad/s，`openarm_right_joint6` 為 1.2 rad/s。右腕用於既有 `wave_goal()` 揮手示範，轉接程式也只對右 `joint6` 使用 `arm.waypoint_wrist_speed`；本版保留此行為。這是模擬示範設定，不是左右硬體額定速度的量測結論。若接手者需要對稱規劃，先確定共同速度，再同步調整 URDF、`robot_profile.yaml`、控制速度與軌跡計時，不能只改成 `endswith('joint6')`。
- 29 個活動關節中，19 個直接受控，另外 8 個為被動腳輪關節、2 個為夾爪 mimic 關節。不要對全部活動關節套用獨立位置驅動。
- 4 個 `fov_*.obj` 是名義視角輔助幾何，僅有 visual、沒有 collision。匯入 Isaac Sim 後應在感測器渲染中隱藏或排除這些 mesh，保留原 optical frame 及其變換。
- 本版 573 次 mesh 引用中，23 次 scale 為 `.001 .001 .001`，其餘為 `1 1 1`。保留每次引用的 scale，不能再對全機做一次毫米轉公尺。

## Isaac Sim 交付邊界

目前驗收包含 WSL Ubuntu-22.04 的模型資源、共用套件編譯與 ROS 描述載入；未完成目標 Isaac Sim 的匯入、物理、相機影像與動作控制驗收，也未完成全新原生 Ubuntu 22.04 的系統安裝驗收。

接手者應記錄 Isaac Sim、URDF Importer、物理引擎、ROS 2 Bridge 與 ROS 2 版本，再依 [跨模擬器對接](跨模擬器對接.md#isaac-sim-匯入與驗收) 驗證。URDF 能載入不代表 Drive 已設定，ROS 2 Bridge 也不會自動提供本專案的 `ros2_control` 硬體接口與控制器。
