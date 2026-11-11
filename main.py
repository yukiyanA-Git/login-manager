import sys
import os
import csv
import traceback
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMessageBox
from PySide6.QtCore import Qt, QPoint, QSharedMemory
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont, QCursor

from crypto_vault import CryptoVault
from overlay_screen import ScreenSelectionOverlay
from account_manager_ui import AccountManagerWindow
from quick_menu import QuickTrayMenu
from autostart_helper import remove_all_registry_autostart

LOG_PATH = r"C:\Users\Iwamoto\.gemini\antigravity\scratch\password-manager-app\debug_run.log"

def log_msg(msg: str):
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass

def excepthook(exc_type, exc_value, exc_traceback):
    err_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
    print(f"[App Error]\n{err_msg}")
    log_msg(f"[App Error]\n{err_msg}")

sys.excepthook = excepthook

def ensure_icon_file(target_dir: str) -> str:
    icon_path = os.path.join(target_dir, "app_icon.png")
    if not os.path.exists(icon_path):
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        painter.setBrush(QColor(0, 120, 212))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(2, 2, 60, 60)

        painter.setPen(QColor(255, 255, 255))
        painter.setFont(QFont("Segoe UI Symbol", 24, QFont.Bold))
        painter.drawText(pixmap.rect(), Qt.AlignCenter, "🔑")
        painter.end()

        pixmap.save(icon_path, "PNG")
    return icon_path

def ensure_import_template_csv(target_dir: str):
    csv_path = os.path.join(target_dir, "import_template.csv")
    headers = [
        "会社名", "製品名1/別名1", "製品名2/別名2", "ID", "パスワード", "セキュリティレベル",
        "第3項目タイトル", "第3項目文字列", "第4項目タイトル", "第4項目文字列",
        "備考", "秘密の質問", "秘密の答え", "カテゴリー", "URL"
    ]
    rows = [
        ["サンプルWebサービス", "サンプルポータル", "ポータル別名", "sample_user@example.com", "password123", "1", "会員番号", "SAMPLE-001", "", "", "サンプルアカウント（記入例）", "", "", "ショッピング", "https://example.com/shopping"],
        ["サンプル金融サービス", "サンプル証券", "", "sample_finance@example.com", "SampleSecurePass#123", "3", "暗証コード", "9999", "口座番号", "SAMPLE-8888", "高セキュリティ設定例", "母親の旧姓", "佐藤", "金融・資産", "https://example.com/finance"],
        ["ダミービジネスツール", "ツール別名1", "ツール別名2", "biz_user@example.com", "dummy_pass_456", "1", "契約番号", "BIZ-12345", "", "", "業務ツール設定例", "", "", "ビジネス", "https://example.com/biz"]
    ]
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    return csv_path

def main():
    log_msg(f"[Start] main() started at pid={os.getpid()} args={sys.argv}")
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # Single Instance Guard via QSharedMemory Mutex
    lock_key = "LoginManager_SingleInstance_Mutex_Key_2026"
    shared_mem = QSharedMemory(lock_key)
    if not shared_mem.create(1):
        log_msg(f"[Single Instance] create(1) failed, error={shared_mem.errorString()}")
        shared_mem.attach()
        shared_mem.detach()
        if not shared_mem.create(1):
            log_msg("[Single Instance] Another instance of LoginManager is already running. Exiting.")
            print("[Single Instance] Another instance of LoginManager is already running. Exiting second instance.")
            sys.exit(0)
    log_msg("[Single Instance] Acquired lock successfully.")

    # Clean up legacy registry keys that caused double launch on startup
    remove_all_registry_autostart()

    app_dir = os.path.dirname(os.path.abspath(__file__))
    icon_file = ensure_icon_file(app_dir)
    ensure_import_template_csv(app_dir)

    log_msg("[Init] Initializing CryptoVault, Overlay, ManagerWindow...")
    vault = CryptoVault()
    overlay = ScreenSelectionOverlay(vault)
    manager_win = AccountManagerWindow(vault, overlay_instance=overlay)
    log_msg("[Init] Initialized UI components successfully.")

    app_icon = QIcon(icon_file)
    app.setWindowIcon(app_icon)

    tray = QSystemTrayIcon(app_icon, app)
    tray.setToolTip("ログインマネージャー - 右クリックでクイック操作")

    quick_menu = QuickTrayMenu(manager_win, overlay)
    tray.setContextMenu(quick_menu)

    def on_tray_activated(reason):
        overlay.hide()
        if reason == QSystemTrayIcon.Context:
            quick_menu.build_menu()
            quick_menu.popup(QCursor.pos())

    tray.activated.connect(on_tray_activated)
    tray.show()

    tray.showMessage(
        "ログインマネージャー常駐完了",
        "右下の 🔑 アイコンを右クリックするとクイック操作メニューが開きます！",
        QSystemTrayIcon.Information,
        4000
    )

    is_autostart = "--autostart" in sys.argv
    if not is_autostart:
        manager_win.show()
        manager_win.raise_()
        manager_win.activateWindow()

    log_msg("[App] Entering Qt event loop app.exec()...")
    ret = app.exec()
    log_msg(f"[Exit] app.exec() returned {ret}")
    sys.exit(ret)

if __name__ == "__main__":
    main()
