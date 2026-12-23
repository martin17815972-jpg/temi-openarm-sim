# 開發與維護資料

一般使用者由 [專案首頁](../README.md) 或 [操作指南](../docs/操作指南.md) 開始。此目錄集中模型工具、驗證基準、離線套件與發布範本。

| 資料夾 | 用途 |
|---|---|
| `scripts/` | 預覽環境安裝、模型預覽與驗證入口 |
| `tools/` | 相機幾何、模型檢查及打包程式；`preview/requirements.txt` 為預覽相依 |
| `results/` | 相機圖片、檢查輸出及程式仍會引用的基準模型 |
| `model_sources/` | 組裝驗證所需的原始參考幾何 |
| `validation/` | 各次交付的實測紀錄，歷史路徑保留當時內容 |
| `packaging/shared/` | 共用包的 README 與操作腳本範本 |
| `vendor/` | 離線套件說明；完整測試包另附 `wheels/` |

由專案根目錄執行 `bash development/scripts/preview.sh --check` 或 `bash development/scripts/verify_model.sh`。安裝及圖形預覽步驟見操作指南；發布方式見 [GitHub 更新與交付](../docs/GitHub建置與更新.md)。
