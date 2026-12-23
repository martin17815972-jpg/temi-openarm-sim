# URDF 交付說明

## 這次交付的是哪個模型

目前 URDF 包含 temi 底盤、升降柱、OpenArm 左右七軸手臂、原兩指夾爪、中央 D455 與左右手腕 D405。**不包含 OmniHand O10。** O10 安裝提案不是已完成的組裝模型，沒有放進這份交付 URDF。

如果對方要求的是這套現有機器人的 URDF 與網格，這裡就是對應資料。如果要求 O10 已組裝模型、特定模擬器的控制外掛、實機驅動或相機資料流，還需要針對該需求另行整合與驗收。

## 檔案位置

相對於 GitHub 專案根目錄：

```text
ros2_workspace/src/temi_description/
├── urdf/temi.urdf       主機器人描述
├── meshes/             STL／OBJ 外觀與碰撞網格
├── config/             關節、單位、相機位置與視角來源
├── launch/             ROS 2 描述與 TF 發布入口
├── CMakeLists.txt      ROS 2 模型套件安裝規則
├── package.xml         套件名稱與相依
├── LICENSE             授權檔
└── README.md           此模型套件的使用說明
```

**主檔是 [temi.urdf](../ros2_workspace/src/temi_description/urdf/temi.urdf)。** 外觀引用 `package://temi_description/meshes/...`，所以只傳一個 `.urdf` 不足以保證對方看到完整模型。請提供整個 `temi_description/` 套件或 [跨模擬器共用包](https://github.com/martin17815972-jpg/temi-openarm-sim/releases/latest/download/temi_openarm_shared.zip)。

共用包解壓後為 `temi-openarm-shared/`；模型在 `ros2_workspace/src/temi_description/`，另有 `temi_interfaces` 與 `temi_control` 供對接共用控制程式。它不含 MuJoCo 後端或離線 Python 套件。只需要模型時，取出整個 `temi_description/` 即可。

## 與 MuJoCo 檔案的差別

| 檔案 | 格式與用途 |
|---|---|
| `temi_description/urdf/temi.urdf` | URDF；共用 link、joint、外觀、碰撞、慣量與限制描述 |
| `temi_mujoco/models/temi.xml` | MJCF；MuJoCo 場景、致動器與引擎設定 |

這是兩種格式，不能把 `temi.xml` 改副檔名當作 URDF。需要 URDF 時，使用第一列的檔案。共用 URDF 沒有硬綁 MuJoCo 或 Gazebo 外掛；不同引擎仍需自己的匯入與控制設定。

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

最後一行發布 robot_description 與 TF，不會啟動 MuJoCo，也不會控制硬體。活動關節的 TF 需要 joint_states；若要在 RViz 用滑桿看各種姿態，可另外安裝並執行 joint_state_publisher_gui，RViz 的 Fixed Frame 使用 `base_footprint`。這不等同執行手臂控制。

若接手者已經 clone 完整專案，直接使用其中的 `ros2_workspace/src/temi_description` 即可，不必再下載另一份相同模型。

## 匯入條件與模型資料

- 根座標：`base_footprint`；機器人主座標為右手系，X 前、Y 左、Z 上。
- 50 個 links、49 個 joints，其中 29 個活動關節；mesh 引用 573 次，對應 541 個不同網格檔。
- 長度 m、角度 rad、質量 kg、慣量 kg·m²；相機光學框架為 X 右、Y 下、Z 前。
- 網格已有各自的縮放與位置設定，請保留 URDF 內的 scale、origin 與 joint axis，避免重複做毫米／公尺轉換。
- 質量、慣量、碰撞近似與升降限制的來源見 `config/robot_profile.yaml`。部分為模擬設定，不是整機硬體額定資料。
- 相機與支架包含外觀與名義座標；沒有新增附件動態／碰撞或相機影像發布器。

接手者需確認匯入器能解析 `package://` 資源、關節與 mimic 設定。若軟體要求相對路徑、特定碰撞格式或引擎標籤，需依目標軟體轉接。Gazebo／Isaac Sim 的實際匯入和控制尚未在這份交付中驗收，不能只靠 URDF 解析成功就視為完成。
