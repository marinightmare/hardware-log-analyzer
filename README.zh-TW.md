# 硬體測試日誌分析器

把不同來源的硬體紀錄整理成分類、每日趨勢與重複事件。主線是 DRAM／ECC、PCIe 與韌體除錯。

## 重現展示

在專案目錄執行 `python -m pip install .`，再執行下列命令。使用 Python 3.11 以上。

```bash
hwlog examples/platform.log examples/bench.csv --synthetic --out out/demo
```

用瀏覽器開啟輸出目錄中的 `index.html`。

## 程式如何運作

analyzer.py 將記錄逐筆解析，再依有順序的規則分類。cli.py 彙整參數，reporting.py 輸出報告。

## 面試展示

同一個 DIMM A1 多次出現 ECC corrected error 時，先檢查時間、插槽、BIOS 設定與交換測試，再決定是否定位到模組。

可以用以下問題練習說明。分類是依據哪些資訊？如何避免把關鍵字當成根因？大型檔案的摘要和明細為什麼可能有筆數差異？

此作品由 AI 協助開發。範例展示採用合成或模擬資料，請依個人參與程度說明。
