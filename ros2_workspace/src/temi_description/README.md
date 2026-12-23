# temi_description：機器人 URDF 與網格

主檔：[`urdf/temi_openarm.urdf`](urdf/temi_openarm.urdf)。外觀與碰撞網格：[`meshes/`](meshes/)。

模型包含 temi 底盤、升降柱、OpenArm 雙臂、原兩指夾爪、中央 D455 與左右手腕 D405。

使用時保留完整資料夾、`temi_description` 套件名稱與 meshes 路徑。

## 資料夾

| 位置 | 內容 |
|---|---|
| `urdf/` | 主 URDF：links、joints、visual、collision、inertial 與限制 |
| `meshes/` | URDF 以 package:// 引用的 STL／OBJ |
| `config/` | 關節與單位、參數來源、相機安裝和名義視角 |
| `launch/` | robot_state_publisher 的啟動入口 |

將本資料夾放在 ROS 2 工作區的 src 下，載入 Humble 後執行 `colcon build --packages-select temi_description`，再載入 install/setup.bash。可用 `ros2 launch temi_description description.launch.py use_sim_time:=false` 發布模型描述及 TF；活動關節仍需 joint_states。

關節限制與參數來源見 `config/robot_profile.yaml`；模擬器控制接口依共用包的對接說明設定。
