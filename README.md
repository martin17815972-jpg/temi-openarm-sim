# temi + OpenArm 相機版：Ubuntu 22.04 操作說明

## 先選擇下載包

| 使用目的 | 一次下載 | 內容與入口 |
|---|---|---|
| 使用我們的環境開模型、控制及測試 | [測試包：temi_openarm_test.zip](https://github.com/martin17815972-jpg/temi-openarm-sim/releases/latest/download/temi_openarm_test.zip) | 完整 MuJoCo＋ROS 2 工作區、測試檔、離線 Python 套件；依本頁操作 |
| 匯入其他模擬軟體並接上自己的控制後端 | [共用包：temi_openarm_shared.zip](https://github.com/martin17815972-jpg/temi-openarm-sim/releases/latest/download/temi_openarm_shared.zip) | URDF、全部網格、設定、ROS 2 介面與上層控制程式；解壓後看包內 README |

兩包使用相同的相機版 URDF 與原兩指夾爪。共用包不包含 MuJoCo 後端；接手者仍需完成目標模擬器的匯入、控制接口與實際狀態回授，詳見 [跨模擬器對接](docs/跨模擬器對接.md)。下載後先解壓，不需逐一下載資料夾。

[資料夾內容與程式入口](docs/資料夾說明.md)

## 只需要 URDF 的接手者

**主 URDF：[temi.urdf](ros2_workspace/src/temi_description/urdf/temi.urdf)**

| 需要的內容 | 位置 |
|---|---|
| 一次下載 URDF、全部網格及共用控制程式 | [跨模擬器共用包](https://github.com/martin17815972-jpg/temi-openarm-sim/releases/latest/download/temi_openarm_shared.zip) |
| 主 URDF 檔 | [`ros2_workspace/src/temi_description/urdf/temi.urdf`](ros2_workspace/src/temi_description/urdf/temi.urdf) |
| URDF 引用的 STL／OBJ | [`ros2_workspace/src/temi_description/meshes/`](ros2_workspace/src/temi_description/meshes/) |
| 完整 ROS 模型套件 | [`temi_description/`](ros2_workspace/src/temi_description/) |
| 交付內容與載入方式 | [URDF 交付說明](docs/URDF交付說明.md) |

交付模型是 **temi 底盤＋升降柱＋OpenArm 雙臂＋原兩指夾爪＋中央 D455／左右 D405**，尚未包含 OmniHand O10。這份 URDF 是共用機器人描述，不需要先安裝 MuJoCo 才能使用。

URDF 使用 `package://temi_description/meshes/...` 引用外觀與碰撞網格，請連同 `meshes/` 一起取得。若對方只收到單一 `.urdf`，可能看不到完整外觀。匯入其他軟體時需讓它找到 `temi_description` 套件；目標引擎的控制、感測及物理設定仍需另行對接。

交付日期：2026-12-22。適用於原生 Ubuntu 22.04 桌面版、Intel／AMD x86_64 電腦、Python 3.10。模型包含 temi 底盤、升降柱、雙臂、中央 D455 與左右手腕 D405，控制環境使用 ROS 2 Humble。

以下指令都在 Ubuntu 的 Bash 終端執行。第一次使用請依序完成環境準備、模型預覽、ROS 安裝及控制測試。只想看模型可做到第 3 節；要讓手臂動起來，繼續完成第 4～7 節。本文操作的是模擬器。

## 1. 準備電腦

開啟終端（Ctrl+Alt+T），確認作業系統、架構與 Python：

```bash
lsb_release -ds
uname -m
python3 --version
```

應分別看到 Ubuntu 22.04、x86_64、Python 3.10.x。請使用 Ubuntu 系統的 Python，不要在 Conda 環境中安裝本專案。模型視窗需要桌面顯示環境及可用的 OpenGL；首次安裝系統套件和 ROS 需要網路與 sudo 權限。

```bash
sudo apt-get update
sudo apt-get install -y unzip python3-venv python3-pip libgl1 libegl1 libglfw3
```

## 2. 取得專案

### 使用 GitHub 版本

本儲存庫為公開版本，下載不需要先申請協作權限。在 Ubuntu 終端執行：

```bash
sudo apt-get install -y git
mkdir -p ~/temi_projects
git clone https://github.com/martin17815972-jpg/temi-openarm-sim.git ~/temi_projects/temi-openarm-sim
cd ~/temi_projects/temi-openarm-sim
```

後文「專案根目錄」指 `~/temi_projects/temi-openarm-sim`；「控制目錄」指它裡面的 `ros2_workspace`。安裝完成後不要直接搬動資料夾，Python 環境及編譯結果會記錄安裝路徑。

### 使用已交付的完整版本

到 [Releases](https://github.com/martin17815972-jpg/temi-openarm-sim/releases/latest) 下載 `temi_openarm_test.zip` 與 `temi_openarm_test.zip.sha256`，把兩檔放到家目錄，執行：

```bash
cd ~
sha256sum -c temi_openarm_test.zip.sha256
mkdir -p ~/temi_projects
unzip temi_openarm_test.zip -d ~/temi_projects
cd ~/temi_projects/temi-openarm-sim
sha256sum -c SHA256SUMS
```

檢查通過後繼續第 3 節。測試包附離線 Python 套件；GitHub 自動產生的 Source code ZIP 不含這些套件。首次安裝 Ubuntu／ROS 的系統套件仍需連網。要放進其他模擬軟體，改下載共用包並依包內 README 操作。

## 3. 先開模型與相機預覽

在專案根目錄執行：

```bash
cd ~/temi_projects/temi-openarm-sim
bash setup_preview.sh
bash preview.sh --check
bash preview.sh
```

`setup_preview.sh` 建立 `.preview_venv`。GitHub 版本會連網安裝 requirements-preview.txt 的 Python 套件，不需要先安裝 ROS；若已放入完整交付版的 vendor/wheels，則優先使用本機安裝套件。檢查通過會顯示 `"passed": true`，接著應出現完整機器人與三顆相機的視角範圍。

| 按鍵 | 功能 |
|---|---|
| F6 | 中央 D455 視角 |
| F7 | 左手腕 D405 視角 |
| F8 | 右手腕 D405 視角 |
| F9 | 全機視角 |
| F10 | 顯示／隱藏視角線 |
| F11 | 切換深度／RGB 的名義觀察位置 |

部分筆電要配合 Fn。預覽器呈現固定姿態，不執行手臂或底盤控制。關閉視窗後，第二次使用只需進入專案根目錄執行 `bash preview.sh`。

![全機與相機視角](results/camera_fov/camera-fovs-overview.png)

![六個相機預覽位置](results/camera_fov/camera-fovs-previews.png)

相機畫面為模型的合成彩色預覽；本版沒有發布影像、深度、CameraInfo 或點雲。相機外參與視角是名義設計值，接實機時仍需校正。

## 4. 安裝 ROS 2 Humble

如果已經裝好 Humble，且 `/opt/ros/humble/setup.bash` 存在，可跳到第 5 節。新的 Ubuntu 22.04 電腦，按下面步驟安裝。套件來源與安裝方式依 [ROS 2 Humble 官方文件](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html) 整理。

### 4.1 確認 UTF-8

```bash
locale charmap
```

若顯示 `UTF-8`，直接往下。若不是，執行：

```bash
sudo apt-get install -y locales
sudo locale-gen en_US.UTF-8
sudo update-locale LANG=en_US.UTF-8
export LANG=en_US.UTF-8
```

已有中文 UTF-8 環境可沿用，不必更換語系。

### 4.2 設定 ROS 套件來源

```bash
sudo apt-get install -y software-properties-common curl ca-certificates
sudo add-apt-repository -y universe
TEMI_ROS_APT_URL=$(curl -fsSL -o /dev/null -w '%{url_effective}' https://github.com/ros-infrastructure/ros-apt-source/releases/latest)
TEMI_ROS_APT_TAG=${TEMI_ROS_APT_URL##*/}
curl -fL -o /tmp/temi-ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${TEMI_ROS_APT_TAG}/ros2-apt-source_${TEMI_ROS_APT_TAG}.jammy_all.deb"
sudo dpkg -i /tmp/temi-ros2-apt-source.deb
sudo apt-get update
```

每一步都完成後再繼續；若 curl 下載失敗，先確認網路，不要直接往下安裝。

### 4.3 更新系統並安裝

```bash
sudo apt-get upgrade
sudo apt-get install -y ros-humble-desktop ros-dev-tools
source /opt/ros/humble/setup.bash
echo "$ROS_DISTRO"
ros2 --help
```

`ROS_DISTRO` 應顯示 `humble`，`ros2 --help` 應列出可用指令。系統更新後若要求重新開機，完成重開機再繼續。官方文件要求在安裝 ROS 前先更新 Ubuntu，避免舊版 systemd／udev 相依問題。

## 5. 安裝並編譯控制程式

```bash
cd ~/temi_projects/temi-openarm-sim/ros2_workspace
bash install.sh --system
bash run.sh check --headless
```

安裝腳本會安裝 MuJoCo ROS 後端、標準控制器和編譯工具，建立此控制目錄的 `.venv`，並編譯五個 ROS 套件。這個 `.venv` 與預覽用的 `.preview_venv` 分開管理。GitHub 版本會連網安裝 Python 相依；若根目錄已有 vendor/wheels，會優先使用本機套件。apt 系統套件仍需連網。

編譯完成應看到 `5 packages finished`；環境檢查應顯示 `"ready": true`。有套件編譯失敗時，先依錯誤處理，不要接著啟動模擬器。以下 `run.sh` 指令會自行載入 ROS、專案與 Python 環境，不必手動啟用虛擬環境。

## 6. 啟動模擬器與手動底盤控制

### 6.1 開完整模型

在終端 A 執行：

```bash
cd ~/temi_projects/temi-openarm-sim/ros2_workspace
bash run.sh auto
```

這個終端會持續顯示執行訊息，請保持開啟。模型視窗與第 3 節的預覽器是不同入口；要控制手臂，必須使用這裡啟動的模擬器。

另開終端 B（Ctrl+Alt+T），檢查控制器與狀態：

```bash
cd ~/temi_projects/temi-openarm-sim/ros2_workspace
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=80 ROS_LOCALHOST_ONLY=1
ros2 control list_controllers
ros2 topic echo /robot/status --once --qos-durability transient_local
```

應有六組控制器為 `active`，狀態包含 `ready: true`、`mode: auto`、空白的 `owner` 與 `fault_code`。剛啟動時可以稍等幾秒再查。

### 6.2 方向鍵控制底盤

先在終端 A 按 Ctrl+C 關閉 auto，再執行：

```bash
bash run.sh manual
```

點選方向鍵面板，讓它取得鍵盤焦點。上／下為前進／後退，左／右為轉向；放開按鍵、離開面板焦點或按空白鍵會停止底盤命令。方向鍵面板控制底盤，手臂操作見下一節。

同一時間只開一個 `auto`、`manual` 或 `headless` 模擬器。結束時在啟動它的終端按 Ctrl+C，不要只關掉終端 B。

## 7. 控制手臂、升降與完整任務

先關閉 manual，在終端 A 重新執行 `bash run.sh auto`。以下指令在終端 B 逐項執行，等待上一個動作完成再送下一個。

### 7.1 先做一個手臂關節的往返

如果終端 B 是新開的，先載入環境：

```bash
cd ~/temi_projects/temi-openarm-sim/ros2_workspace
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=80 ROS_LOCALHOST_ONLY=1
```

讓右臂第 4 軸在 1 秒內移到 0.12 rad（約 6.9°）：

```bash
ros2 action send_goal /arms/follow_joint_trajectory control_msgs/action/FollowJointTrajectory "{trajectory: {joint_names: [openarm_right_joint4], points: [{positions: [0.12], time_from_start: {sec: 1}}]}}" --feedback
```

成功時應看到 goal 被接受、`Goal finished with status: SUCCEEDED`，結果 `error_code: 0`。接著將該軸回零：

```bash
ros2 action send_goal /arms/follow_joint_trajectory control_msgs/action/FollowJointTrajectory "{trajectory: {joint_names: [openarm_right_joint4], points: [{positions: [0.0], time_from_start: {sec: 1}}]}}" --feedback
```

左臂使用 `openarm_left_joint4`，同樣先到 0.12 rad，再回零：

```bash
ros2 action send_goal /arms/follow_joint_trajectory control_msgs/action/FollowJointTrajectory "{trajectory: {joint_names: [openarm_left_joint4], points: [{positions: [0.12], time_from_start: {sec: 1}}]}}" --feedback
ros2 action send_goal /arms/follow_joint_trajectory control_msgs/action/FollowJointTrajectory "{trajectory: {joint_names: [openarm_left_joint4], points: [{positions: [0.0], time_from_start: {sec: 1}}]}}" --feedback
```

這些例子只改指定的單一關節，其他關節維持原位置。手臂關節名稱為 `openarm_left_joint1`～`joint7` 和 `openarm_right_joint1`～`joint7`；位置單位為 rad。修改其他軸或多軸軌跡前，先查 `src/temi_description/config/robot_profile.yaml` 的限制。多軸 `positions` 的順序必須與 `joint_names` 一致。

### 7.2 升降 20 mm 再回零

確認上面的手臂回零動作已完成，底盤停止，且夾爪維持啟動時的 home 位置：

```bash
bash run.sh client check-lift -0.02
bash run.sh client lift -0.02
bash run.sh client lift 0
```

升降單位為 m，`-0.02` 表示從模型參考零點向下 20 mm。範圍為 -0.170～+0.008 m，展示速度為 0.008 m/s。夾爪 home 是每個手指 0.025 m；手臂未回零、夾爪不在 home 或底盤未停穩時，升降可能被拒絕，原因會顯示在終端及 `control/events`。

### 7.3 導航、升降與手臂的完整流程

```bash
bash run.sh client mission 0.60 0.00 --lift -0.02 --arm right
```

程式會先整理雙臂／夾爪與升降參考位置，再前往目標、下降 20 mm、執行右臂預設動作、手臂回原位，最後升降回零。終端會印出階段切換與總耗時。

測左臂可用：

```bash
bash run.sh client mission 0.60 0.00 --lift -0.02 --arm left
```

目標 `(0.60, 0.00)` 是 odom 座標系的絕對位置，單位為 m；再次送相同座標不代表再前進 0.60 m。`--arm right`／`left` 是預設展示動作，若要自行指定關節軌跡，使用第 7.1 節的 Action。

### 7.4 停止與重新操作

在另一個控制終端執行：

```bash
cd ~/temi_projects/temi-openarm-sim/ros2_workspace
bash run.sh client stop
```

這會停止目前命令、讓底盤停車並保持手臂與升降位置。任務 client 執行中也可按 Ctrl+C 請求取消。模擬停止服務不取代實機急停。

若狀態有故障，先排除原因、確認回授恢復且沒有進行中的任務，再執行：

```bash
bash run.sh client stop --clear-fault
```

需要回到乾淨的初始狀態時，在終端 A 按 Ctrl+C，等程式結束後重開 `bash run.sh auto`。不要以重複送出命令處理 BUSY 或回授中斷。

## 8. 驗收與第二次開啟

模型幾何與相機視角檢查，在專案根目錄執行：

```bash
cd ~/temi_projects/temi-openarm-sim
bash verify_model.sh
```

控制驗收會自行啟動和關閉測試模擬器，預設使用獨立 domain 175。先關閉前面的模擬器，再進入控制目錄執行：

```bash
cd ~/temi_projects/temi-openarm-sim/ros2_workspace
bash verify.sh --gui
```

包含六組標準控制器、手臂軌跡、升降、任務、取消、逾時、回授中斷及 Tk 方向鍵事件。沒有桌面的電腦使用 `bash verify.sh`；無視窗模擬入口為 `bash run.sh headless`。

安裝完成後不必每次重裝。只看模型，在專案根目錄執行 `bash preview.sh`；控制機器人，在控制目錄執行 `bash run.sh auto`，另開終端送指令。新的 ROS CLI 終端仍須依第 7.1 節載入環境；使用 `bash run.sh client ...` 則由腳本處理。

修改控制程式後在控制目錄執行 `bash build.sh`，再重開模擬器。另一台電腦重新 clone 並安裝，不複製 `.venv`、`build` 或 `install`。同學協作見 [CONTRIBUTING](CONTRIBUTING.md)。

## 9. 專案內容與後續開發

專案根目錄各資料夾的用途如下；更細的子資料夾與修改入口見 [資料夾說明](docs/資料夾說明.md)。

| 路徑 | 內容 |
|---|---|
| `docs/` | 安裝排錯、資料夾導覽、ROS 介面、相機機構、驗收與 GitHub 操作說明 |
| `ros2_workspace/` | ROS 2 控制工作區，包含五個套件、安裝／編譯／啟動腳本及控制驗證 |
| `ros2_workspace/src/temi_description` | 共用 URDF、網格、關節限制、相機座標與視角參數 |
| `ros2_workspace/src/temi_interfaces` | Action、Service、Message 定義 |
| `ros2_workspace/src/temi_control` | 任務協調、標準控制器轉接、方向鍵與 client |
| `ros2_workspace/src/temi_mujoco` | 後端模型、致動器設定與啟動程式 |
| `ros2_workspace/src/temi_mujoco_plugins` | 底盤、被動關節與接觸回授 |
| `mechanical/` | D455 基座與 D405 安裝件的 STEP／STL，供機構檢視與製作參考 |
| `model_sources/` | 驗證組裝位置時使用的相機原始幾何參考檔 |
| `tools/` | 不依賴 ROS 的模型預覽、相機幾何、投影與模型引用檢查工具 |
| `packaging/shared/` | 共用包的 README 與安裝、編譯、啟動、檢查腳本範本 |
| `results/` | 相機組裝與視角預覽圖、檢查結果，以及驗證需要的基準模型 |
| `validation/` | 交付時的測試結果、環境紀錄與操作指令驗收紀錄 |
| `vendor/` | 離線套件使用說明；完整下載包另附 `wheels/` 與套件版本清單 |

根目錄的 `setup_preview.sh`、`preview.sh`、`verify_model.sh` 分別用於安裝預覽環境、開啟模型、檢查模型。控制程式的 `install.sh`、`build.sh`、`run.sh`、`verify.sh` 放在 `ros2_workspace/`。

介面細節見 [程式與 ROS 介面](docs/程式與ROS介面.md)，相機框架與機構見 [相機與機構](docs/相機與機構.md)，錯誤處理見 [安裝與排錯](docs/安裝與排錯.md)，檢查項目見 [驗收方式](docs/驗收方式.md)。GitHub 首次上傳、Releases 和邀請同學見 [GitHub 建置與更新](docs/GitHub建置與更新.md)。Windows／WSL 的補充操作放在安裝與排錯文件末尾。

模型與控制流程已在本機 Ubuntu 22.04／WSL 測試，包含解壓移位、重新編譯及完整任務；尚未在接手者的原生 Ubuntu 電腦完成驗收。相機附件為視覺模型，沒有新增附件質量、慣量、碰撞或感測資料發布器；實機整合另需硬體驅動與校正。
