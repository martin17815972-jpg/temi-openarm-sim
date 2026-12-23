# 跨模擬器共用包

此包提供相機版機器人與原兩指夾爪的 URDF、完整網格、關節與相機設定、ROS 2 介面及上層控制程式。接到其他模擬器時，需先完成控制接口與狀態回授的對接。

## 內容在哪裡

| 位置 | 內容 |
|---|---|
| `ros2_workspace/src/temi_description/urdf/temi_openarm.urdf` | 主 URDF |
| `ros2_workspace/src/temi_description/meshes/` | URDF 引用的 STL／OBJ，必須一起保留 |
| `ros2_workspace/src/temi_description/config/` | 關節、單位、限制、控制接口、相機安裝與視角 |
| `ros2_workspace/src/temi_interfaces/` | 任務與升降 Action、服務和狀態訊息 |
| `ros2_workspace/src/temi_control/` | 上層協調、任務、client、標準控制器轉接與設定 |
| `ros2_workspace/scripts/` | 共用層與模型引用驗證 |
| `docs/mechanical/` | 相機支架 CAD 參考 |
| `docs/` | ROS 接口、URDF 交付及跨模擬器對接說明 |
| `docs/validation/` | 此共用包的隔離驗證結果 |

URDF 有 50 links、29 個活動關節，透過 `package://temi_description/meshes/...` 引用網格。只需模型時，可取用整個 `temi_description/`。

## 安裝與共用層檢查

以下以 Ubuntu 22.04 x86_64、ROS 2 Humble 為操作環境。先依 [完整專案的 ROS 安裝步驟](https://github.com/martin17815972-jpg/temi-openarm-sim/blob/main/docs/操作指南.md#4-安裝-ros-2-humble) 安裝 ROS，再把 `temi_openarm_shared.zip` 放到家目錄：

```bash
sudo apt-get install -y unzip
mkdir -p ~/temi_projects
unzip ~/temi_openarm_shared.zip -d ~/temi_projects
cd ~/temi_projects/temi-openarm-shared
sha256sum -c SHA256SUMS
cd ros2_workspace
bash install.sh --system
bash verify.sh
```

安裝腳本會安裝共用 ROS 相依與 PyYAML，編譯三個共用套件。第一次需要網路與 sudo；已有系統相依可執行 `bash install.sh`。`verify.sh` 檢查模型引用及共用程式的引擎獨立性。

只發布模型描述與 TF：

```bash
bash run.sh description use_sim_time:=false
```

活動關節需要 joint_states；顯示模型可使用 RViz 或目標模擬器的匯入器。

## 接到自己的模擬軟體

先閱讀 [跨模擬器對接](../../../docs/跨模擬器對接.md)。目標引擎需要提供控制接口、六組控制器、實際關節與底盤回授、時鐘及相應監控資料。這些就緒後，在共用包的 `ros2_workspace/` 執行：

```bash
bash run.sh control mode:=auto
```

另開終端進入相同位置，再送指令：

```bash
bash run.sh client mission 0.60 0.00 --lift -0.02 --arm right
bash run.sh client stop
```

模型載入細節見 [URDF 交付說明](../../../docs/URDF交付說明.md)，訊息與單位見 [程式與 ROS 介面](../../../docs/程式與ROS介面.md)。要使用我們已完成的模擬測試流程，請下載另一份 `temi_openarm_test.zip`。
