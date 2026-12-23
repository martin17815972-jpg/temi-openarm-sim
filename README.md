# temi + OpenArm 相機版

包含 temi 底盤、升降柱、OpenArm 雙臂、原兩指夾爪，以及中央 D455 與左右手腕 D405。

[共用包](https://github.com/martin17815972-jpg/temi-openarm-sim/releases/latest/download/temi_openarm_shared.zip) · [測試包](https://github.com/martin17815972-jpg/temi-openarm-sim/releases/latest/download/temi_openarm_test.zip) · [主 URDF](ros2_workspace/src/temi_description/urdf/temi_openarm.urdf) · [操作指南](docs/操作指南.md)

## 預覽模型

Ubuntu 22.04／WSL2 Ubuntu-22.04，於完整專案根目錄執行：

```bash
bash development/scripts/setup_preview.sh
bash development/scripts/preview.sh --check
bash development/scripts/preview.sh
```

預覽不需要 ROS；完整環境準備、相機快捷鍵與控制步驟見 [操作指南](docs/操作指南.md)。

![全機與相機視角](development/results/camera_fov/camera-fovs-overview.png)

## 文件

首頁三個資料夾：`ros2_workspace/` 為模型與控制、`docs/` 為說明與 CAD、`development/` 為工具與驗證資料。

- [安裝與操作指南](docs/操作指南.md)：安裝、預覽、底盤、雙臂、升降與任務。
- [URDF 交付說明](docs/URDF交付說明.md) · [跨模擬器對接](docs/跨模擬器對接.md)：模型交付與 Isaac Sim 注意事項。
- [ROS 介面](docs/程式與ROS介面.md) · [相機與機構](docs/相機與機構.md)：控制契約、座標與 CAD。
- [安裝與排錯](docs/安裝與排錯.md) · [驗收方式](docs/驗收方式.md)：故障處理與檢查入口。
- [資料夾說明](docs/資料夾說明.md) · [協作方式](docs/CONTRIBUTING.md) · [版本發布](docs/GitHub建置與更新.md)。

模型與控制流程已於 Ubuntu 22.04／WSL 環境驗證；Isaac Sim 實際匯入與控制連動仍需在目標環境驗收。
