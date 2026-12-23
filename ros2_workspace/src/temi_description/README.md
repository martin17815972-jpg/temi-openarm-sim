# temi_description：機器人 URDF 與網格

主檔：[`urdf/temi.urdf`](urdf/temi.urdf)。外觀與碰撞網格：[`meshes/`](meshes/)。

模型包含 temi 底盤、升降柱、OpenArm 雙臂、原兩指夾爪、中央 D455 與左右手腕 D405。尚未包含 OmniHand O10。

這是一個獨立於 MuJoCo 的 ROS 2 描述套件。交給需要 URDF 的接手者時，提供整個資料夾，保留 `temi_description` 套件名稱與 meshes 路徑；單一 URDF 不會包含 STL／OBJ 幾何本身。

## 資料夾

| 位置 | 內容 |
|---|---|
| `urdf/` | 主 URDF：links、joints、visual、collision、inertial 與限制 |
| `meshes/` | URDF 以 package:// 引用的 STL／OBJ |
| `config/` | 關節與單位、參數來源、相機安裝和名義視角 |
| `launch/` | robot_state_publisher 的啟動入口 |

將本資料夾放在 ROS 2 工作區的 src 下，載入 Humble 後執行 `colcon build --packages-select temi_description`，再載入 install/setup.bash。可用 `ros2 launch temi_description description.launch.py use_sim_time:=false` 發布模型描述及 TF；活動關節仍需 joint_states。

這個入口不啟動模擬器或硬體控制。相機資料流、實機驅動及其他引擎的控制整合需另行處理。參數界線見 `config/robot_profile.yaml`。
