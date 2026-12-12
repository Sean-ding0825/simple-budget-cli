# 極簡記帳小程式（Simple Budget）

程式設計期末專題。以 Python 3 標準函式庫（json / os / datetime）實作的終端機記帳工具。

## 功能
1. 新增消費紀錄（自動帶入當日日期，含空值／非數字／負數防呆）
2. 查詢明細與總花費
3. 刪除指定編號紀錄（含編號範圍防呆）

資料以 JSON 格式儲存在 `expenses.json`。

## 執行
```bash
python budget.py
```

## 組員分工
| 組員 | 負責模組 |
|---|---|
| 丁相輔 | main()、load_data()、save_data() |
| 陳威宏 | add_expense() |
| 王彥喬 | show_expenses() |
| 邱建鈞 | delete_expense() |
