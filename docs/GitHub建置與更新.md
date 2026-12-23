# GitHub 更新與交付

## 分享與下載

專案網址：[temi-openarm-sim](https://github.com/martin17815972-jpg/temi-openarm-sim)。儲存庫為公開，查看及下載不需邀請。

[Releases](https://github.com/martin17815972-jpg/temi-openarm-sim/releases/latest) 提供兩份 ZIP：

| 檔案 | 用途 |
|---|---|
| `temi_openarm_test.zip` | 完整模型預覽、ROS 2 模擬控制、驗收程式及離線 Python 套件 |
| `temi_openarm_shared.zip` | URDF、網格、共用 ROS 介面與控制程式，供其他模擬器對接 |

每包另附 `.zip.sha256`。接手者選擇所需的 ZIP，解壓後依包內 README 操作。

## 更新原始碼

在本機專案目錄操作：

```bash
cd ~/temi_projects/temi-openarm-sim
git pull --ff-only
git status
git diff
```

完成修改及驗證後，提交指定檔案：

```bash
git add 修改的檔案路徑
git diff --cached --stat
git commit -m "Describe the change"
git push
```

提交前確認清單沒有 `.venv`、build、install、log 或個人設定。模型使用的 STL、OBJ、STEP 應保留。

## 重新產生兩份下載包

先將新增檔案加入 Git，再執行：

```bash
python3 development/tools/package_deliveries.py --output ~/temi_deliveries --wheels-from ~/temi_openarm_test.zip
```

`--wheels-from` 指向已驗收、含 `development/vendor/wheels` 的測試包。輸出目錄會有兩份 ZIP、各自的 `.zip.sha256` 與打包報告；每個 ZIP 內另有 `SHA256SUMS`。

發布前從新 ZIP 解壓，依各包 README 重新編譯與驗證，並確認主檔為 `ros2_workspace/src/temi_description/urdf/temi_openarm.urdf`。

## 更新 Releases

為已合併且驗證通過的提交建立新版本標籤與 Release，附上兩個 ZIP 及各自的校驗檔，並設定為 Latest。保留舊版供追溯；上傳後檢查預設下載連結及 SHA256。

GitHub 自動提供的 Source code 壓縮檔只有儲存庫內容；離線 Python 套件在另附的測試包中。

共同開發與 Pull Request 流程見 [CONTRIBUTING](CONTRIBUTING.md)。
