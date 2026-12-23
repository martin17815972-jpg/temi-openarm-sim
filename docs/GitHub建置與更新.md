# GitHub 建置與更新

這份文件給專案維護者使用。原始碼與模型放在儲存庫；已驗收、包含離線 Python 套件的完整 ZIP 放在 Releases。同學平常用 clone／pull 取得程式，想直接測試交付版則下載 Release 附件。

## 1. 在網頁建立空儲存庫

本專案已建立為公開儲存庫：[martin17815972-jpg/temi-openarm-sim](https://github.com/martin17815972-jpg/temi-openarm-sim)。建立其他新專案時，可開啟 [建立儲存庫](https://github.com/new?name=temi-openarm-sim&visibility=public)。

| 欄位 | 設定 |
|---|---|
| Repository name | `temi-openarm-sim` |
| Description | `temi 與 OpenArm 雙臂相機模型及 ROS 2 模擬控制` |
| Visibility | 本專案使用 Public，讀取與下載不必邀請 |
| Add README | 不選，本機已經有 |
| Add .gitignore | 不選，本機已經有 |
| Choose a license | 不新增，保留專案現有授權檔 |
| Git hash algorithm | 保持預設 SHA-1，與本機版本一致 |

按 Create repository。完成後在 Code／Quick setup 複製 HTTPS 網址，形式為 `https://github.com/你的帳號/temi-openarm-sim.git`。儲存庫建立方式見 [GitHub 官方說明](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository)。

## 2. 本機資料夾與登入

這台電腦已整理的資料夾是：

```text
/home/ty/temi_frontpoint/temi_openarm/github/temi-openarm-sim
```

使用這台電腦的 WSL Ubuntu 終端：

```bash
cd ~/temi_frontpoint/temi_openarm/github/temi-openarm-sim
sudo apt-get update
sudo apt-get install -y git gh
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git
```

依終端提示，在瀏覽器完成 GitHub 登入及裝置授權。驗證碼、密碼與 token 留在自己的登入流程，不需要貼到聊天。`gh auth setup-git` 會設定 Git 使用 GitHub CLI 的登入資料，詳見 [GitHub CLI 登入說明](https://cli.github.com/manual/gh_auth_login)。

若改在另一台原生 Ubuntu 操作，先把這份 GitHub 專案資料夾複製到 `~/temi_projects/temi-openarm-sim`，在那裡執行後續命令。資料夾尚未包含 `.git` 時先執行 `git init -b main --object-format=sha1`。

## 3. 設定提交者並建立第一版

下面設定只影響此儲存庫。把顯示名稱和信箱換成自己的資料；可在 [GitHub 信箱設定](https://github.com/settings/emails) 找到可用的 noreply 信箱。

```bash
git config user.name "你的顯示名稱"
git config user.email "你的GitHub提交信箱"
git status
git add .
git diff --cached --stat
git commit -m "Initial camera simulation handoff"
```

第一次狀態裡應有 README、docs、模型與 src，沒有 `.venv`、build、install、log 或完整 ZIP。這份本機資料夾已放好 `.gitignore`，仍建議提交前看一次清單。

## 4. 連接 GitHub 並上傳

從第 1 步複製網址後執行：

```bash
read -r -p '貼上儲存庫的 HTTPS 網址：' TEMI_REPO_URL
git remote add origin "$TEMI_REPO_URL"
git remote -v
git push -u origin main
```

這是初次設定。若提示 origin 已存在，先用 `git remote -v` 確認，不要重複執行 add。若 push 提示遠端已有提交，先確認網頁是否建立了額外 README，不要直接 force push。

上傳後重新整理 GitHub 網頁，應看到 README、docs、mechanical、ros2_workspace、tools、results 與 validation。原始碼和模型的單檔目前均小於 100 MiB，這一版不需要先設定 Git LFS；模型後續若持續新增或變大，再評估 LFS。GitHub 的一般 Git 單檔上限與 Releases 用法見 [大型檔案說明](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)。

## 5. 放上可直接下載的交付版

兩份交付包位於這台電腦桌面「組裝」：

- `temi_openarm_test.zip` 與 `.zip.sha256`：完整測試環境與離線 Python 套件。
- `temi_openarm_shared.zip` 與 `.zip.sha256`：URDF、網格、共用介面與上層控制程式，不含 MuJoCo 後端。

重新打包時，先將交付修改加入 Git，再執行下面指令。`--wheels-from` 指向一份已驗收、含 `vendor/wheels` 的測試包；輸出請放在儲存庫外。

```bash
python3 tools/package_deliveries.py --output ~/temi_deliveries --wheels-from ~/temi_openarm_test.zip
```

每包內有 `SHA256SUMS`，旁邊有 ZIP 校驗檔。對外發布前要從輸出包重新解壓、編譯並驗證，而非直接帶入本機的安裝結果。

到儲存庫的 Releases → Draft a new release：

1. 建立 tag：`camera-ubuntu22`，Target 選 main。
2. 標題填 `Ubuntu 22.04 相機模型與控制程式`。
3. 說明寫清楚含 D455／雙 D405、Ubuntu 22.04／ROS 2 Humble、離線 Python 套件與驗收紀錄。
4. 附上兩個 ZIP 及各自 `.sha256`，共四個檔案；說明區列出兩包用途與直接下載連結。
5. 確認附件上傳完成，再按 Publish release。

GitHub 自動提供的 Source code ZIP 只有儲存庫內容，不含 vendor/wheels。要離線 Python 安裝套件的同學，應下載你另外附上的完整交付 ZIP。發布方式見 [GitHub Releases 官方說明](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)。

## 6. 分享與協作

本專案為 Public，分享儲存庫或 Releases 網址即可讓同學查看與下載；需要直接推送程式的同學才需邀請協作。若使用 Private 儲存庫，需在 Settings → Collaborators／Manage access，透過 Add people 邀請同學的 GitHub 帳號，對方接受後才能存取。確認邀請的是要一起接手此專案的帳號；協作時依 CONTRIBUTING 使用分支與 Pull Request。

把儲存庫網址與 Release 下載位置交給同學。接手者使用自己的 GitHub 帳號登入，不共用維護者帳號。

## 7. 之後更新

```bash
git status
git diff
git add 修改的檔案路徑
git commit -m "Describe the change"
git push
```

另一台電腦或同學取得更新：

```bash
git pull --ff-only
cd ros2_workspace
bash build.sh
```

每次交付可以用新的 tag 與 Release 保存當次可執行版本。協作分支與 Pull Request 操作見根目錄 CONTRIBUTING.md。
