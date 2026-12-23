# 協作方式

使用 Ubuntu 22.04、ROS 2 Humble、Python 3.10。第一次安裝與操作見 [專案首頁](../README.md)。

修改前先更新 main，再開自己的分支：

```bash
git switch main
git pull --ff-only
git switch -c feature/arm-control
```

修改控制程式後，進入 `ros2_workspace`，執行 `bash build.sh` 及相關操作驗證。調整機器人或相機模型時，在根目錄執行 `bash development/scripts/verify_model.sh`，確認網格路徑與框架仍可載入；若改動既有基準設定，也應一併更新驗證方式與文件。

提交前執行 `git status` 和 `git diff`，只加入這次修改的檔案。不要提交 Python 環境、build／install／log、個人設定或下載的安裝套件。STL、OBJ、STEP 是此專案必要模型，應保留在版本中。

```bash
git add 修改的檔案路徑
git commit -m "Describe the change"
git push -u origin feature/arm-control
```

到 GitHub 建立 Pull Request，說明修改內容與實際驗證結果，由另一位同學確認後合併。任務目標、ROS 介面、關節名稱、SI 單位或相機框架有改動時，請同步更新 README 或 docs。
