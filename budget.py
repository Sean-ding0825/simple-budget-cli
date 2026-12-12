"""
專案名稱：極簡記帳小程式 (Simple Budget)

組員分工：丁相輔（主選單與 JSON 讀寫容錯）、陳威宏（新增消費與防呆）、王彥喬（明細查詢與總額統計）、邱建鈞（刪除紀錄與範圍防呆）
功能：新增消費、檢視明細與總額、刪除紀錄、JSON 自動存檔
"""

import json
import os
from datetime import datetime

# 以程式檔所在資料夾為基準存放資料檔，避免在 Spyder 等工具執行時，
# 因「目前工作目錄」不同而把 expenses.json 存到別的地方、下次讀不到資料
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "expenses.json")


# ==========================================
# 區塊一：檔案讀寫模組（負責：丁相輔）
# 來源標註：[AI 產生後修改] ChatGPT 初版經手動補上 JSONDecodeError 容錯；
#           資料檔路徑、損毀檔備份與欄位檢查由 Claude 協助加入並經測試
# ==========================================
def is_valid_record(r) -> bool:
    """檢查單筆紀錄是否為含 date、item（字串）與 amount（正整數）的 dict。"""
    return (
        isinstance(r, dict)
        and isinstance(r.get("date"), str)
        and isinstance(r.get("item"), str)
        and type(r.get("amount")) is int  # 用 type() 排除 True/False（bool 是 int 的子類別）
        and r["amount"] > 0
    )


def backup_broken_file() -> str:
    """將有問題的資料檔改名備份（檔名加上時間），避免下次存檔時把舊資料直接覆蓋掉。"""
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = os.path.join(BASE_DIR, f"expenses_broken_{stamp}.json")
    n = 1
    while os.path.exists(backup):  # 同一秒內重複備份時加上編號，避免覆蓋前一份備份
        backup = os.path.join(BASE_DIR, f"expenses_broken_{stamp}_{n}.json")
        n += 1
    os.replace(DATA_FILE, backup)
    return os.path.basename(backup)


def load_data() -> list:
    """從 JSON 讀取記帳清單。

    - 檔案不存在：回傳空 list（第一次執行）。
    - 檔案損毀或最外層不是 list：先備份原檔並顯示警告，再回傳空 list。
    - 部分紀錄欄位錯誤：只保留正確的紀錄，原檔備份後改寫為正確內容。
    """
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, UnicodeDecodeError):
        data = None  # 檔案內容損毀或編碼錯誤

    # 損毀，或 JSON 格式正確但最外層不是 list（例如被改成 {}），後續 append / pop 會出錯
    if not isinstance(data, list):
        name = backup_broken_file()
        print(f"[警告] 資料檔格式損毀，已備份為 {name}，本次以空白清單啟動。")
        return []

    valid = [r for r in data if is_valid_record(r)]
    if len(valid) < len(data):
        name = backup_broken_file()
        save_data(valid)  # 立即寫回正確的紀錄，避免沒有操作就離開時資料檔不見
        print(f"[警告] 略過 {len(data) - len(valid)} 筆格式錯誤的紀錄，原檔已備份為 {name}。")
    return valid


def save_data(records: list) -> None:
    """將記帳清單寫回 JSON 檔案，確保資料持久化保存。"""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


# ==========================================
# 區塊二：新增消費紀錄（負責：陳威宏）
# 來源標註：[自己撰寫 + 除錯修正] 攔截空值、非數字與小於等於 0 的金額
# ==========================================
def add_expense(records: list) -> None:
    """接收使用者輸入並驗證後，新增一筆消費紀錄並即時存檔。"""
    item = input("消費項目（如 午餐、飲料）：").strip()
    if not item:
        print("[錯誤] 項目不可為空白。")
        return

    # 金額防呆：攔截非數字（ValueError）與小於等於 0 的邊界值
    try:
        amount = int(input("消費金額（整數）：").strip())
        if amount <= 0:
            print("[錯誤] 金額必須大於 0。")
            return
    except ValueError:
        print("[錯誤] 請輸入有效的整數金額。")
        return

    record = {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "item": item,
        "amount": amount
    }
    records.append(record)
    save_data(records)
    print(f"[成功] 已新增：{item} ${amount}")


# ==========================================
# 區塊三：查詢明細與總花費（負責：王彥喬）
# 來源標註：[自己撰寫] 採用 enumerate 從 1 編號並同步累計總額
# ==========================================
def show_expenses(records: list) -> None:
    """條列顯示所有消費紀錄並計算總花費。"""
    if not records:
        print("\n目前沒有任何消費紀錄。")
        return

    print("\n--- 消費明細 ---")
    total = 0
    for idx, r in enumerate(records, start=1):
        print(f"{idx}. [{r['date']}] {r['item']}：${r['amount']}")
        total += r["amount"]
    print(f"----------------\n總花費：${total}")


# ==========================================
# 區塊四：刪除指定紀錄（負責：邱建鈞）
# 來源標註：[AI 產生直接使用] 含編號範圍與型別防呆
# ==========================================
def delete_expense(records: list) -> None:
    """依據顯示編號刪除對應消費紀錄，並同步寫回 JSON。"""
    show_expenses(records)
    if not records:
        return

    try:
        idx = int(input("請輸入要刪除的編號：").strip())
        if 1 <= idx <= len(records):
            removed = records.pop(idx - 1)
            save_data(records)
            print(f"[成功] 已刪除：{removed['item']} ${removed['amount']}")
        else:
            print("[錯誤] 編號超出範圍。")
    except ValueError:
        print("[錯誤] 請輸入數字編號。")


# ==========================================
# 區塊五：主選單迴圈（負責：丁相輔）
# 來源標註：[自己撰寫] 程式主進入點與指令路由（docstring 與註解由 Claude 協助補充）
# ==========================================
def main() -> None:
    """程式主進入點：啟動時載入資料，並以迴圈顯示選單、依選擇呼叫對應功能。

    所有功能共用同一份記憶體中的 records（list），
    新增與刪除時由各功能自行呼叫 save_data() 立即存檔，因此離開時不需再另外存檔。
    """
    records = load_data()  # 啟動時讀取 expenses.json，檔案不存在或損毀時得到空 list
    while True:
        print("\n=== 極簡記帳小程式 ===")
        print("1. 新增消費")
        print("2. 查詢明細與總額")
        print("3. 刪除紀錄")
        print("0. 離開")

        # 使用 strip() 去除前後空白，避免輸入「 1 」時被判定為無效選項
        choice = input("請選擇功能：").strip()
        if choice == "1":
            add_expense(records)
        elif choice == "2":
            show_expenses(records)
        elif choice == "3":
            delete_expense(records)
        elif choice == "0":
            print("已儲存並離開。")
            break
        else:
            print("[錯誤] 請輸入 0~3。")


# 程式進入點；Ctrl+C / 輸入中斷的處理由 Claude 協助加入
if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # 使用者按 Ctrl+C 或輸入被中斷時正常結束；資料在每次新增/刪除時已即時存檔，不會遺失
        print("\n已中斷並離開。")
