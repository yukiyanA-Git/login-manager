import os
import sys
import csv
import json
import threading
import requests
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog, QMessageBox,
    QDialog, QFormLayout, QLineEdit, QComboBox, QGroupBox, QTextEdit, QApplication,
    QFrame, QTabWidget, QTextBrowser, QSizePolicy
)
from PySide6.QtCore import Qt, QUrl, QTimer
from PySide6.QtGui import QColor, QFont, QClipboard, QDesktopServices, QPixmap

from autostart_helper import is_autostart_enabled, set_autostart

class DataMigrationHelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("💡 PCのお引っ越し ＆ バックアップ保存 完全ガイド")
        self.resize(600, 480)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        title_label = QLabel("<b>💡 パスワードデータのバックアップ ＆ 新PCへの移行手順</b>")
        title_label.setStyleSheet("font-size: 14px; color: #1F2937;")
        layout.addWidget(title_label)

        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        html_content = """
        <style>
            body { font-family: sans-serif; font-size: 12px; color: #374151; line-height: 1.6; }
            h3 { color: #0078D4; margin-top: 14px; margin-bottom: 6px; border-bottom: 1px solid #E5E7EB; padding-bottom: 4px; }
            .box { background-color: #F3F4F6; border-left: 4px solid #0078D4; padding: 10px; margin: 8px 0; border-radius: 4px; }
            .tip { background-color: #ECFDF5; border-left: 4px solid #10B981; padding: 10px; margin: 8px 0; border-radius: 4px; }
            ul { margin-top: 4px; padding-left: 20px; }
            li { margin-bottom: 4px; }
            b { color: #111827; }
        </style>

        <div class="box">
            <b>🔑 本アプリの基本動作（ローカル安全設計）</b><br>
            本アプリはお客様のセキュリティとプライバシーを守るため、<b>通常時は100%完全オフライン（PC内部のAES-256暗号化ファイル）</b>で安全・高速に動作します。
        </div>

        <h3>📦 方法1. CSVファイルを使ったお引っ越し（手軽・おすすめ）</h3>
        <p>USBメモリやファイル共有を使って、最も簡単かつ確実にデータを移行できます。</p>
        <ul>
            <li><b>【旧PCでの操作】</b>: 管理画面の <b>[📤 登録データをCSV出力(バックアップ)]</b> をクリックし、CSVファイルをUSBメモリ等に保存します。</li>
            <li><b>【新PCでの操作】</b>: 新しいPCにLoginManagerをインストール後、管理画面の <b>[📥 CSV一括取り込み]</b> をクリックして先ほどのファイルを選択します。一秒で全データが復元されます！</li>
        </ul>

        <h3>📱 方法2. 他端末・スマホ連携について</h3>
        <p>セキュリティおよびプライバシー保護のため、外部サーバーを介するクラウド同期は停止されています。</p>
        <ul>
            <li><b>【端末間移行】</b>: 現在は最も確実・安全な「CSVファイルを使ったお引っ越し（方法1）」をご利用ください。</li>
            <li><b>【今後のアップデート】</b>: インターネットを経由しない、安全な完全オフライン暗号化QRコード連携を準備中です。</li>
        </ul>

        <div class="tip">
            <b>🛡️ 定期バックアップのススメ</b><br>
            万が一のパソコンの故障や紛失に備え、定期的に<b>「CSV出力」</b>を行って安全な場所にバックアップを保管しておくことを推奨いたします。
        </div>
        """
        browser.setHtml(html_content)
        layout.addWidget(browser)

        btn_close = QPushButton("閉じる")
        btn_close.setStyleSheet("background-color: #0078D4; color: white; font-weight: bold; padding: 6px 20px;")
        btn_close.clicked.connect(self.accept)

        btn_box = QHBoxLayout()
        btn_box.addStretch()
        btn_box.addWidget(btn_close)
        layout.addLayout(btn_box)


class OnDemandCloudDialog(QDialog):
    def __init__(self, firebase_client, mode="backup", parent=None):
        super().__init__(parent)
        self.firebase = firebase_client
        self.mode = mode

        is_backup = (mode == "backup")
        self.setWindowTitle("☁️ オンデマンド・クラウド保存 (暗号化バックアップ)" if is_backup else "☁️ クラウドからデータを復元")
        self.setFixedWidth(440)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        info_text = (
            "<b>安全な一時クラウドバックアップ保存</b><br>"
            "暗証確認後、あなた専用のGoogleクラウド保存領域へデータを安全送信します。<br>"
            "<b>※保存完了後、通信は即座に完全自動切断されます。</b>"
        ) if is_backup else (
            "<b>クラウドからの安全データ復元</b><br>"
            "暗証確認後、以前保存したバックアップデータをGoogleクラウドからダウンロード復元します。<br>"
            "<b>※復元完了後、通信は即座に完全自動切断されます。</b>"
        )

        info_label = QLabel(info_text)
        info_label.setWordWrap(True)
        info_label.setStyleSheet("color: #374151; font-size: 11px;")
        layout.addWidget(info_label)

        form = QFormLayout()

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("例: your_name@gmail.com")

        self.pin_input = QLineEdit()
        self.pin_input.setEchoMode(QLineEdit.Password)
        self.pin_input.setPlaceholderText("マスターPIN (4〜6桁 / 初期: 1234)")

        form.addRow("Googleメールアドレス:", self.email_input)
        form.addRow("マスターPIN (暗証番号):", self.pin_input)
        layout.addLayout(form)

        btn_box = QHBoxLayout()
        btn_cancel = QPushButton("キャンセル")
        btn_cancel.clicked.connect(self.reject)

        btn_action = QPushButton("☁️ 今すぐクラウドへ保存" if is_backup else "☁️ クラウドからデータを復元")
        btn_action.setStyleSheet("background-color: #0078D4; color: white; font-weight: bold; padding: 6px 14px;")
        btn_action.clicked.connect(self.do_action)

        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_action)
        layout.addLayout(btn_box)

    def do_action(self):
        email = self.email_input.text().strip()
        pin = self.pin_input.text().strip()

        if not email or "@" not in email:
            QMessageBox.warning(self, "入力エラー", "有効なGoogleメールアドレスを入力してください。")
            return

        if not pin:
            QMessageBox.warning(self, "入力エラー", "マスターPIN（暗証番号）を入力してください。")
            return

        self.user_email = email
        self.user_pin = pin
        self.accept()


class MasterPinSettingDialog(QDialog):
    def __init__(self, firebase_client, is_initial=False, parent=None):
        super().__init__(parent)
        self.firebase = firebase_client
        self.is_initial = is_initial
        title = "🔑 マスターPINの初回設定" if is_initial else "🔑 マスターPINの変更"
        self.setWindowTitle(title)
        self.setFixedWidth(440)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        if is_initial:
            info_text = (
                "<b>【重要】マスターPIN（暗証番号）を新規設定してください</b><br>"
                "本アプリを安全にご利用いただくため、4桁以上のマスターPINを設定します。<br>"
                "※ 設定変更、CSVバックアップ出力、高セキュリティ認証時に使用します。"
            )
        else:
            info_text = (
                "<b>予備マスターPIN（高セキュリティ解除用）の変更</b><br>"
                "Windows Helloが使えない環境や会社PCで使う暗証番号（4桁以上）と、思い出せるヒントを設定します。"
            )

        info_label = QLabel(info_text)
        info_label.setWordWrap(True)
        info_label.setStyleSheet("color: #374151; font-size: 11px;")
        layout.addWidget(info_label)

        form = QFormLayout()
        if not is_initial:
            self.old_pin_input = QLineEdit()
            self.old_pin_input.setEchoMode(QLineEdit.Password)
            self.old_pin_input.setPlaceholderText("現在のマスターPIN")
            form.addRow("現在のマスターPIN:", self.old_pin_input)
        else:
            self.old_pin_input = None

        self.new_pin_input = QLineEdit()
        self.new_pin_input.setEchoMode(QLineEdit.Password)
        self.new_pin_input.setPlaceholderText("新しいマスターPIN (4桁以上)")

        self.confirm_pin_input = QLineEdit()
        self.confirm_pin_input.setEchoMode(QLineEdit.Password)
        self.confirm_pin_input.setPlaceholderText("新しいマスターPIN (確認用再入力)")

        self.hint_input = QLineEdit()
        self.hint_input.setText(self.firebase.master_pin_hint)
        self.hint_input.setPlaceholderText("例: 生年月日の組み合わせ / 愛車のナンバー")

        form.addRow("マスターPIN (4桁以上):" if is_initial else "新しいマスターPIN:", self.new_pin_input)
        form.addRow("新しいPIN(確認):", self.confirm_pin_input)
        form.addRow("忘れた時のヒント:", self.hint_input)
        layout.addLayout(form)

        btn_box = QHBoxLayout()
        if not is_initial:
            btn_cancel = QPushButton("キャンセル")
            btn_cancel.clicked.connect(self.reject)
            btn_box.addWidget(btn_cancel)

        btn_save = QPushButton("💾 設定して開始" if is_initial else "💾 マスターPINを保存")
        btn_save.setStyleSheet("background-color: #0078D4; color: white; font-weight: bold; padding: 6px 14px;")
        btn_save.clicked.connect(self.do_save)
        btn_box.addWidget(btn_save)
        layout.addLayout(btn_box)

    def reject(self):
        if self.is_initial:
            QMessageBox.warning(self, "PIN設定必須", "初回起動時はマスターPINの設定が必要です。")
            return
        super().reject()

    def do_save(self):
        if self.old_pin_input is not None:
            old_typed = self.old_pin_input.text().strip()
            if not self.firebase.verify_master_pin(old_typed):
                QMessageBox.warning(self, "エラー", "現在のマスターPINが正しくありません。")
                return

        new_typed = self.new_pin_input.text().strip()
        confirm_typed = self.confirm_pin_input.text().strip()
        hint_typed = self.hint_input.text().strip()

        if len(new_typed) < 4:
            QMessageBox.warning(self, "エラー", "新しいマスターPINは4桁以上で入力してください。")
            return

        if new_typed != confirm_typed:
            QMessageBox.warning(self, "エラー", "新しいマスターPINと確認用の入力が一致しません。")
            return

        self.firebase.save_master_pin(new_typed, hint=hint_typed)
        QMessageBox.information(self, "設定完了", "マスターPINおよびヒントメモを正常に保存しました。")
        self.accept()


class AccountAddDialog(QDialog):
    def __init__(self, initial_name: str = "", logo_b64: str = "", initial_password: str = "", edit_data: dict = None, overlay_callback=None, parent=None):
        super().__init__(parent)
        self.edit_data = edit_data
        is_edit = bool(edit_data)

        self.setWindowTitle("✏️ アカウント情報の編集" if is_edit else "新しいログイン情報の登録")
        self.setFixedWidth(470)
        self.overlay_callback = overlay_callback
        self.logo_b64 = logo_b64 or (edit_data.get("logo_image", "") if edit_data else "")
        self.extra_expanded = is_edit

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        logo_box = QHBoxLayout()
        self.logo_status_label = QLabel("🖼️ ロゴ画像: あり (比較照合可能)" if self.logo_b64 else "🖼️ ロゴ画像: 未登録")
        self.logo_status_label.setStyleSheet("color: #059669; font-weight: bold; font-size: 11px;" if self.logo_b64 else "color: #9CA3AF; font-size: 11px;")

        btn_capture_logo = QPushButton("🖼️ 画面からロゴ画像を取得/変更")
        btn_capture_logo.setStyleSheet("background-color: #059669; color: white; font-size: 11px; font-weight: bold;")
        btn_capture_logo.clicked.connect(self.trigger_capture_logo)

        logo_box.addWidget(self.logo_status_label)
        logo_box.addStretch()
        logo_box.addWidget(btn_capture_logo)
        layout.addLayout(logo_box)

        form_layout = QFormLayout()
        form_layout.setSpacing(10)

        name_layout = QHBoxLayout()
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("例: サンプルWebサービス, ダミーポータル")

        clip_text = QApplication.clipboard().text().strip()
        if is_edit:
            self.name_input.setText(edit_data.get("name", ""))
        elif initial_name:
            self.name_input.setText(initial_name)
        elif clip_text and len(clip_text) < 50:
            self.name_input.setText(clip_text)

        btn_ocr_fill = QPushButton("📋 コピー文/画面から自動入力")
        btn_ocr_fill.setStyleSheet("background-color: #4F46E5; color: white; font-size: 11px; font-weight: bold;")
        btn_ocr_fill.clicked.connect(self.trigger_auto_fill)

        name_layout.addWidget(self.name_input)
        name_layout.addWidget(btn_ocr_fill)
        form_layout.addRow("会社名 *:", name_layout)

        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("例: user@example.com / ID")
        if is_edit:
            self.user_input.setText(edit_data.get("username", ""))
        form_layout.addRow("ID / メール *:", self.user_input)

        pass_layout = QHBoxLayout()
        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.Normal)
        self.pass_input.setPlaceholderText("パスワード")
        if is_edit:
            self.pass_input.setText(edit_data.get("password", ""))
        elif initial_password:
            self.pass_input.setText(initial_password)

        self.btn_gen_pass = QPushButton("🎲 自動生成")
        self.btn_gen_pass.setToolTip("条件を指定して安全なパスワードを自動生成")
        self.btn_gen_pass.setStyleSheet("background-color: #2563EB; color: white; font-weight: bold; padding: 4px 10px; font-size: 11px;")
        self.btn_gen_pass.clicked.connect(self.open_generator_for_field)

        self.btn_toggle_pass = QPushButton("👁️")
        self.btn_toggle_pass.setToolTip("パスワードの表示/伏字(●)を切り替え")
        self.btn_toggle_pass.setFixedWidth(36)
        self.btn_toggle_pass.setStyleSheet("background-color: #374151; color: white; font-weight: bold; padding: 4px;")
        self.btn_toggle_pass.clicked.connect(self.toggle_pass_visibility)

        pass_layout.addWidget(self.pass_input)
        pass_layout.addWidget(self.btn_gen_pass)
        pass_layout.addWidget(self.btn_toggle_pass)
        form_layout.addRow("パスワード *:", pass_layout)

        self.level_combo = QComboBox()
        self.level_combo.addItem("🟢 セキュリティ：低 (認証なし・すぐ表示)", 1)
        self.level_combo.addItem("🔒 セキュリティ：高 (顔認証/指紋/PINを要求)", 3)
        if is_edit:
            idx = self.level_combo.findData(edit_data.get("security_level", 1))
            if idx >= 0:
                self.level_combo.setCurrentIndex(idx)
        form_layout.addRow("セキュリティレベル *:", self.level_combo)

        layout.addLayout(form_layout)

        self.btn_toggle_extra = QPushButton("－ 詳細・製品名(別名)を隠す (▲)" if is_edit else "＋ 製品名(別名)・備考・秘密の質問を追加 (オプション)")
        self.btn_toggle_extra.setStyleSheet("background-color: #374151; color: #F3F4F6; font-size: 11px;")
        self.btn_toggle_extra.clicked.connect(self.toggle_extra_fields)
        layout.addWidget(self.btn_toggle_extra)

        self.extra_widget = QWidget()
        extra_form = QFormLayout(self.extra_widget)
        extra_form.setContentsMargins(0, 0, 0, 0)
        extra_form.setSpacing(8)

        f1_layout = QHBoxLayout()
        self.field1_name_input = QLineEdit()
        self.field1_name_input.setPlaceholderText("項目名 (例: 契約番号)")
        self.field1_name_input.setFixedWidth(150)
        self.field1_val_input = QLineEdit()
        self.field1_val_input.setPlaceholderText("文字列 (例: C12345678)")

        if is_edit:
            f1_n = edit_data.get("field1_name", "")
            if f1_n and f1_n != "追加項目1":
                self.field1_name_input.setText(f1_n)
            self.field1_val_input.setText(edit_data.get("field1_value") or edit_data.get("alias1", ""))

        f1_layout.addWidget(self.field1_name_input)
        f1_layout.addWidget(self.field1_val_input)

        f2_layout = QHBoxLayout()
        self.field2_name_input = QLineEdit()
        self.field2_name_input.setPlaceholderText("項目名 (例: 法人コード)")
        self.field2_name_input.setFixedWidth(150)
        self.field2_val_input = QLineEdit()
        self.field2_val_input.setPlaceholderText("文字列 (例: CORP-998)")

        if is_edit:
            f2_n = edit_data.get("field2_name", "")
            if f2_n and f2_n != "追加項目2":
                self.field2_name_input.setText(f2_n)
            self.field2_val_input.setText(edit_data.get("field2_value") or edit_data.get("alias2", ""))

        f2_layout.addWidget(self.field2_name_input)
        f2_layout.addWidget(self.field2_val_input)

        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("メモ、製品名別名、補足など")
        self.notes_input.setFixedHeight(45)
        if is_edit:
            self.notes_input.setPlainText(edit_data.get("notes", ""))

        self.sec_q_input = QLineEdit()
        self.sec_q_input.setPlaceholderText("例: 母親の旧姓 / 初めて飼ったペット")
        if is_edit:
            self.sec_q_input.setText(edit_data.get("sec_question", ""))

        self.sec_a_input = QLineEdit()
        self.sec_a_input.setPlaceholderText("秘密の答え")
        if is_edit:
            self.sec_a_input.setText(edit_data.get("sec_answer", ""))

        self.category_input = QLineEdit()
        self.category_input.setText(edit_data.get("category", "一般") if is_edit else "一般")

        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://...")
        if is_edit:
            self.url_input.setText(edit_data.get("url", ""))

        extra_form.addRow("🔑 第3の認証項目:", f1_layout)
        extra_form.addRow("🔑 第4の認証項目:", f2_layout)
        extra_form.addRow("備考・メモ:", self.notes_input)
        extra_form.addRow("秘密の質問:", self.sec_q_input)
        extra_form.addRow("秘密の答え:", self.sec_a_input)
        extra_form.addRow("カテゴリー:", self.category_input)
        extra_form.addRow("URL:", self.url_input)

        self.extra_widget.setVisible(self.extra_expanded)
        layout.addWidget(self.extra_widget)

        btn_box = QHBoxLayout()
        btn_cancel = QPushButton("キャンセル")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("更新保存" if is_edit else "保存")
        btn_save.setStyleSheet("background-color: #0078D4; color: white; font-weight: bold; padding: 6px 16px;")
        btn_save.clicked.connect(self.accept)

        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_save)
        layout.addLayout(btn_box)

    def toggle_pass_visibility(self):
        if self.pass_input.echoMode() == QLineEdit.Normal:
            self.pass_input.setEchoMode(QLineEdit.Password)
            self.btn_toggle_pass.setText("🔒")
        else:
            self.pass_input.setEchoMode(QLineEdit.Normal)
            self.btn_toggle_pass.setText("👁️")

    def open_generator_for_field(self):
        from password_generator_dialog import PasswordGeneratorDialog
        dialog = PasswordGeneratorDialog(parent=self, for_field_callback=self.set_field_password)
        dialog.exec()

    def set_field_password(self, pw: str):
        self.pass_input.setText(pw)
        self.pass_input.setEchoMode(QLineEdit.Normal)
        self.btn_toggle_pass.setText("👁️")

    def trigger_capture_logo(self):
        if self.overlay_callback:
            self.hide()
            self.overlay_callback(self.set_logo_and_reopen)

    def set_logo_and_reopen(self, detected_name: str, logo_b64: str = ""):
        if logo_b64:
            self.logo_b64 = logo_b64
            self.logo_status_label.setText("🖼️ ロゴ画像: キャプチャ登録完了")
            self.logo_status_label.setStyleSheet("color: #059669; font-weight: bold; font-size: 11px;")
        if detected_name and not self.name_input.text():
            self.name_input.setText(detected_name)
        self.show()

    def toggle_extra_fields(self):
        self.extra_expanded = not self.extra_expanded
        self.extra_widget.setVisible(self.extra_expanded)
        if self.extra_expanded:
            self.btn_toggle_extra.setText("－ 詳細・製品名(別名)を隠す (▲)")
        else:
            self.btn_toggle_extra.setText("＋ 製品名(別名)・備考・秘密の質問を追加 (オプション)")

    def trigger_auto_fill(self):
        clip_text = QApplication.clipboard().text().strip()
        if clip_text and len(clip_text) < 50:
            self.name_input.setText(clip_text)
            return

        if self.overlay_callback:
            self.hide()
            self.overlay_callback(self.set_company_name_and_reopen)

    def set_company_name_and_reopen(self, detected_name: str, logo_b64: str = ""):
        if detected_name:
            self.name_input.setText(detected_name)
        if logo_b64:
            self.logo_b64 = logo_b64
            self.logo_status_label.setText("🖼️ ロゴ画像: あり (比較照合可能)")
            self.logo_status_label.setStyleSheet("color: #059669; font-weight: bold; font-size: 11px;")
        self.show()

    def get_data(self):
        f1_name = self.field1_name_input.text().strip()
        f1_val = self.field1_val_input.text().strip()
        f2_name = self.field2_name_input.text().strip()
        f2_val = self.field2_val_input.text().strip()

        return {
            "name": self.name_input.text().strip(),
            "alias1": f1_val,
            "alias2": f2_val,
            "field1_name": f1_name,
            "field1_value": f1_val,
            "field2_name": f2_name,
            "field2_value": f2_val,
            "username": self.user_input.text().strip(),
            "password": self.pass_input.text().strip(),
            "security_level": self.level_combo.currentData(),
            "notes": self.notes_input.toPlainText().strip(),
            "sec_question": self.sec_q_input.text().strip(),
            "sec_answer": self.sec_a_input.text().strip(),
            "category": self.category_input.text().strip(),
            "url": self.url_input.text().strip(),
            "logo_image": self.logo_b64
        }


OFFICIAL_10_APPS = [
    {
        "id": "chronos",
        "name": "Chronos",
        "subName": "カレンダー＆付箋メモ",
        "category": "スケジュール・生産性",
        "desc": "タイムブロック型カレンダーとデジタル付箋を融合した yukiyanArt 旗艦アプリ",
        "imageIcon": "https://yukiyanart-feedback-hub.web.app/assets/icons/chronos.png"
    },
    {
        "id": "desk_chat",
        "name": "Desk Chat",
        "subName": "デスクチャット",
        "category": "コミュニケーション",
        "desc": "デスク上で作業しながら快適にメッセージ送受信できるスリムチャットツール",
        "imageIcon": "https://yukiyanart-feedback-hub.web.app/assets/icons/desk_chat.png"
    },
    {
        "id": "login_manager",
        "name": "LoginManager",
        "subName": "ログイン＆パスワード管理",
        "category": "セキュリティ・管理",
        "desc": "暗号化された安全なパスワード保管庫と一発ログインアシスタントツール",
        "imageIcon": "https://yukiyanart-feedback-hub.web.app/assets/icons/pass_manager.png"
    },
    {
        "id": "aura_gallery",
        "name": "AURAGALLERY",
        "subName": "デジタルアート美術室",
        "category": "アート・バーチャルギャラリー",
        "desc": "作品を3Dアクリル額縁で飾る全公開個室ポータル＆バーチャル展示室アプリ",
        "imageIcon": "https://yukiyanart-feedback-hub.web.app/assets/icons/aura_gallery.jpg"
    },
    {
        "id": "strategy_note",
        "name": "STRATEGYNOTE",
        "subName": "戦略思考・マインドマップメモ",
        "category": "アイディア・思考整理",
        "desc": "戦略的な思考整理とマインドマップ風ノート作成を行えるナレッジツール",
        "imageIcon": "https://yukiyanart-feedback-hub.web.app/assets/icons/strategy_note.jpg"
    },
    {
        "id": "sub_monitor_manager",
        "name": "SubMonitorManager",
        "subName": "マルチモニター仮想画面管理",
        "category": "システム・ディスプレイ",
        "desc": "マルチディスプレイのレイアウトとサブモニター仮想画面配置を最適化するツール",
        "imageIcon": "https://yukiyanart-feedback-hub.web.app/assets/icons/sub_monitor_manager.png"
    },
    {
        "id": "input_nexus",
        "name": "InputNexus",
        "subName": "入力デバイス・キーバインド統合管理",
        "category": "ユーティリティ・入力",
        "desc": "キーボード・マウス・各種入力デバイスのカスタムマッピングと統合管理",
        "imageIcon": "https://yukiyanart-feedback-hub.web.app/assets/icons/input_nexus.jpg"
    },
    {
        "id": "widget_de_news",
        "name": "widgetでnews",
        "subName": "デスクトップ常駐ニュース＆雨雲・PCモニター",
        "category": "デスクトップ・ニュース",
        "desc": "デスクトップ上に常駐し、最新ニュース・リアルタイム雨雲レーダー・PC負荷状況を表示",
        "imageIcon": "https://yukiyanart-feedback-hub.web.app/assets/icons/widget_de_news.png"
    },
    {
        "id": "numpre_shift",
        "name": "動くナンプレ",
        "subName": "スライド×数独 脳トレパズル",
        "category": "ゲーム・パズル",
        "desc": "スライドパズルと数独（ナンプレ）を組み合わせた新感覚の思考型脳トレパズルゲーム",
        "imageIcon": "https://yukiyanart-feedback-hub.web.app/assets/icons/numpre_shift.png"
    },
    {
        "id": "hex_bastion",
        "name": "HEX BASTION",
        "subName": "六角形グリッド防衛戦略",
        "category": "ゲーム・ストラテジー",
        "desc": "ヘキサゴン（六角形）マップ上で繰り広げられるシミュレーション防衛ストラテジーゲーム",
        "imageIcon": "https://yukiyanart-feedback-hub.web.app/assets/icons/hex_bastion.jpg"
    }
]
FALLBACK_LOGO_URL = "https://yukiyanart-feedback-hub.web.app/assets/icons/yukiyanart_logo.jpg"


class AccountManagerWindow(QMainWindow):
    def __init__(self, vault_instance, overlay_instance=None):
        super().__init__()
        self.vault = vault_instance
        self.overlay = overlay_instance

        self.setWindowTitle("ログインマネージャー - アカウント管理 & 設定")
        self.resize(960, 600)
        self.init_ui()

    def closeEvent(self, event):
        event.ignore()
        self.hide()

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(100, self.check_initial_pin_setup)

    def check_initial_pin_setup(self):
        if not self.vault.firebase.is_pin_set():
            dialog = MasterPinSettingDialog(self.vault.firebase, is_initial=True, parent=self)
            dialog.exec()

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        header_box = QGroupBox("セキュリティ ＆ バックアップ動作設定")
        header_layout = QHBoxLayout(header_box)

        self.status_label = QLabel("🟢 ローカル安全動作モード (完全オフライン保存中)")
        self.status_label.setFont(QFont("Segoe UI", 9, QFont.Bold))
        self.status_label.setStyleSheet("color: #059669;")

        btn_cloud_save = QPushButton("☁️ クラウド同期 (停止中)")
        btn_cloud_save.setStyleSheet("background-color: #6B7280; color: white; padding: 4px 10px;")
        btn_cloud_save.setToolTip("セキュリティ保護のため停止中。CSVバックアップをご利用ください。")
        btn_cloud_save.clicked.connect(self.on_cloud_backup_clicked)

        btn_cloud_restore = QPushButton("☁️ クラウド復元 (停止中)")
        btn_cloud_restore.setStyleSheet("background-color: #6B7280; color: white; padding: 4px 10px;")
        btn_cloud_restore.setToolTip("セキュリティ保護のため停止中。CSVインポートをご利用ください。")
        btn_cloud_restore.clicked.connect(self.on_cloud_restore_clicked)

        btn_help_guide = QPushButton("💡 PCお引っ越し・移行ガイド")
        btn_help_guide.setStyleSheet("background-color: #4F46E5; color: white; font-weight: bold; padding: 4px 10px;")
        btn_help_guide.clicked.connect(self.open_migration_guide)

        btn_pin = QPushButton("🔑 マスターPIN変更")
        btn_pin.setStyleSheet("background-color: #374151; color: white; font-weight: bold; padding: 4px 10px;")
        btn_pin.clicked.connect(self.open_master_pin_dialog)

        self.btn_autostart = QPushButton()
        self.update_autostart_button_style()
        self.btn_autostart.clicked.connect(self.toggle_autostart)

        header_layout.addWidget(self.status_label)
        header_layout.addStretch()
        header_layout.addWidget(btn_cloud_save)
        header_layout.addWidget(btn_cloud_restore)
        header_layout.addWidget(btn_help_guide)
        header_layout.addWidget(btn_pin)
        header_layout.addWidget(self.btn_autostart)
        main_layout.addWidget(header_box)

        action_layout = QHBoxLayout()

        btn_add = QPushButton("＋ 新規アカウント追加")
        btn_add.setStyleSheet("background-color: #10B981; color: white; font-weight: bold; padding: 6px 14px;")
        btn_add.clicked.connect(lambda: self.open_add_dialog())

        btn_gen = QPushButton("🎲 パスワード自動生成")
        btn_gen.setStyleSheet("background-color: #0078D4; color: white; font-weight: bold; padding: 6px 14px;")
        btn_gen.setToolTip("数字のみ(PIN)から英数記号混在まで、安全なパスワードを自動生成してそのまま登録")
        btn_gen.clicked.connect(self.open_password_generator_dialog)

        btn_template = QPushButton("📄 CSV雛形データを出力")
        btn_template.setStyleSheet("background-color: #059669; color: white; font-weight: bold; padding: 6px 12px;")
        btn_template.clicked.connect(self.export_csv_template)

        btn_export = QPushButton("📤 登録データをCSV出力(バックアップ)")
        btn_export.setStyleSheet("background-color: #2563EB; color: white; font-weight: bold; padding: 6px 12px;")
        btn_export.clicked.connect(self.export_all_accounts_csv)

        btn_import = QPushButton("📥 CSV一括取り込み")
        btn_import.setStyleSheet("background-color: #6366F1; color: white; font-weight: bold; padding: 6px 14px;")
        btn_import.clicked.connect(self.import_csv)

        btn_test_overlay = QPushButton("🔍 クリップボード / 画面で検索")
        btn_test_overlay.setStyleSheet("background-color: #0078D4; color: white; font-weight: bold; padding: 6px 14px;")
        btn_test_overlay.clicked.connect(self.trigger_search)

        action_layout.addWidget(btn_add)
        action_layout.addWidget(btn_gen)
        action_layout.addWidget(btn_template)
        action_layout.addWidget(btn_export)
        action_layout.addWidget(btn_import)
        action_layout.addStretch()
        action_layout.addWidget(btn_test_overlay)
        main_layout.addLayout(action_layout)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["会社名 (製品名)", "ロゴ画像", "ID / ユーザー名", "セキュリティ設定", "備考 / 秘密の質問", "操作"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        main_layout.addWidget(self.table)

        # ✨【自社広告 ＋ 問合せボタン統合バー（パターンβ / LoginManagerスタイル）】
        self.current_app_id = "login_manager"
        self.promo_apps = [app for app in OFFICIAL_10_APPS if app.get("id") != self.current_app_id]
        self.current_promo_idx = 0
        self.promo_icon_cache = {}

        ad_frame = QFrame()
        ad_frame.setObjectName("yukiyanArtBanner")
        ad_frame.setStyleSheet("""
            QFrame#yukiyanArtBanner {
                background-color: rgba(17, 24, 39, 0.92);
                border: 1px solid rgba(255, 255, 255, 0.14);
                border-radius: 8px;
                padding: 2px 8px;
            }
        """)
        ad_layout = QHBoxLayout(ad_frame)
        ad_layout.setContentsMargins(6, 3, 6, 3)
        ad_layout.setSpacing(8)

        # 1. 自社ブランドロゴ
        self.brand_logo_label = QLabel()
        self.brand_logo_label.setFixedSize(22, 22)
        logo_pix = self.get_promo_pixmap("yukiyanart_logo.jpg", FALLBACK_LOGO_URL)
        if logo_pix and not logo_pix.isNull():
            self.brand_logo_label.setPixmap(logo_pix.scaled(22, 22, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        ad_layout.addWidget(self.brand_logo_label)

        brand_label = QLabel("<b>yukiyanArt</b>")
        brand_label.setStyleSheet("color: #F9FAFB; font-size: 11px; font-weight: bold; font-family: 'Segoe UI', sans-serif;")
        ad_layout.addWidget(brand_label)

        div1 = QLabel("｜")
        div1.setStyleSheet("color: #4B5563; font-size: 11px;")
        ad_layout.addWidget(div1)

        # 2. 公式10作品マスター（自アプリ login_manager を除外した9作品の自動ローテーション）
        # プロモ アイコン
        self.promo_icon_label = QLabel()
        self.promo_icon_label.setFixedSize(24, 24)
        self.promo_icon_label.setStyleSheet("border-radius: 4px; background: rgba(255,255,255,0.05);")
        ad_layout.addWidget(self.promo_icon_label)

        # プロモ テキストレイアウト（上段: アプリ名・サブ名・カテゴリ / 下段: 説明文）
        promo_text_layout = QVBoxLayout()
        promo_text_layout.setContentsMargins(0, 0, 0, 0)
        promo_text_layout.setSpacing(1)

        self.promo_title_label = QLabel()
        self.promo_title_label.setStyleSheet("font-family: 'Segoe UI', sans-serif;")
        self.promo_desc_label = QLabel()
        self.promo_desc_label.setStyleSheet("color: #9CA3AF; font-size: 10px; font-family: 'Segoe UI', sans-serif;")
        self.promo_desc_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.promo_desc_label.setMinimumWidth(50)

        promo_text_layout.addWidget(self.promo_title_label)
        promo_text_layout.addWidget(self.promo_desc_label)
        ad_layout.addLayout(promo_text_layout, stretch=1)

        # 前後ナビボタン
        btn_nav_style = """
            QPushButton {
                background-color: rgba(255, 255, 255, 0.08);
                border: 1px solid rgba(255, 255, 255, 0.18);
                color: #E5E7EB;
                font-weight: bold;
                font-size: 11px;
                border-radius: 3px;
                min-width: 20px;
                max-width: 20px;
                min-height: 20px;
                max-height: 20px;
                padding: 0px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.22);
                color: #FFFFFF;
            }
        """
        self.btn_promo_prev = QPushButton("‹")
        self.btn_promo_prev.setStyleSheet(btn_nav_style)
        self.btn_promo_prev.setToolTip("前の自社アプリ")
        self.btn_promo_prev.clicked.connect(lambda: self.rotate_promo(-1))
        ad_layout.addWidget(self.btn_promo_prev)

        self.btn_promo_next = QPushButton("›")
        self.btn_promo_next.setStyleSheet(btn_nav_style)
        self.btn_promo_next.setToolTip("次の自社アプリ")
        self.btn_promo_next.clicked.connect(lambda: self.rotate_promo(1))
        ad_layout.addWidget(self.btn_promo_next)

        # 詳細を見る（開く）ボタン
        self.btn_promo_cta = QPushButton("詳細を見る ↗")
        self.btn_promo_cta.setStyleSheet("""
            QPushButton {
                background-color: rgba(59, 130, 246, 0.25);
                border: 1px solid rgba(96, 165, 250, 0.5);
                color: #93C5FD;
                font-weight: bold;
                font-size: 10px;
                padding: 3px 8px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: rgba(59, 130, 246, 0.45);
                color: #FFFFFF;
            }
        """)
        self.btn_promo_cta.clicked.connect(self.open_current_promo_url)
        ad_layout.addWidget(self.btn_promo_cta)

        # 区切り（問合せは横に配置）
        div2 = QLabel("｜")
        div2.setStyleSheet("color: #4B5563; font-size: 11px;")
        ad_layout.addWidget(div2)

        # 3. 問合せボタン（右側：区切り線の横に [💬 ご意見・問合せ ↗] ボタン）
        btn_feedback = QPushButton("💬 ご意見・問合せ ↗")
        btn_feedback.setStyleSheet("""
            QPushButton {
                background-color: rgba(16, 185, 129, 0.18);
                border: 1px solid rgba(52, 211, 153, 0.45);
                border-radius: 4px;
                color: #6EE7B7;
                font-weight: bold;
                font-size: 10.5px;
                padding: 3px 9px;
            }
            QPushButton:hover {
                background-color: rgba(16, 185, 129, 0.35);
                color: #FFFFFF;
            }
        """)
        btn_feedback.setToolTip("yukiyanArt サポート・ご意見・問合せ窓口を開く")
        btn_feedback.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(f"https://yukiyanart-feedback-hub.web.app/?app_id={self.current_app_id}")))
        ad_layout.addWidget(btn_feedback)

        main_layout.addWidget(ad_frame)

        # 初期表示 ＆ 6秒ごとの自動ローテーションタイマー開始
        self.update_promo_card()
        self.promo_timer = QTimer(self)
        self.promo_timer.timeout.connect(lambda: self.rotate_promo(1))
        self.promo_timer.start(6000)

        # オンラインから最新 promo_apps.json を非同期取得
        threading.Thread(target=self.fetch_online_promo_data, daemon=True).start()

        self.refresh_table()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.adjust_promo_text()

    def adjust_promo_text(self):
        if not hasattr(self, 'promo_desc_label') or not hasattr(self, 'promo_apps') or not self.promo_apps:
            return
        app = self.promo_apps[self.current_promo_idx]
        full_desc = app.get("desc", "")
        available_width = self.promo_desc_label.width()
        if available_width < 60:
            self.promo_desc_label.setText("")
        else:
            fm = self.promo_desc_label.fontMetrics()
            elided = fm.elidedText(full_desc, Qt.ElideRight, available_width)
            self.promo_desc_label.setText(elided)

    def fetch_online_promo_data(self):
        try:
            url = "https://yukiyanart-feedback-hub.web.app/data/promo_apps.json"
            res = requests.get(url, timeout=5)
            if res.status_code == 200:
                data = res.json()
                if isinstance(data, list) and len(data) > 0:
                    filtered = [item for item in data if item.get("id") != self.current_app_id]
                    if filtered:
                        self.promo_apps = filtered
                        QTimer.singleShot(0, self.update_promo_card)
        except Exception:
            pass

    def get_promo_pixmap(self, filename_or_name, image_url=None):
        if filename_or_name in self.promo_icon_cache:
            return self.promo_icon_cache[filename_or_name]

        # 1. ローカル探索
        meipass = getattr(sys, '_MEIPASS', None)
        base_dirs = []
        if meipass:
            base_dirs.extend([
                os.path.join(meipass, "assets", "icons"),
                os.path.join(meipass, "assets"),
                meipass
            ])
        base_dirs.extend([
            os.path.join(os.path.dirname(__file__), "assets", "icons"),
            os.path.join(os.path.dirname(__file__), "assets"),
            os.path.dirname(__file__),
            r"C:\Users\mabou.DESKTOP-LEOA8QH\.gemini\antigravity\scratch\password-manager-app\assets\icons",
            r"C:\Users\mabou.DESKTOP-LEOA8QH\.gemini\antigravity\scratch\sliding-sudoku\assets\icons"
        ])
        for d in base_dirs:
            p = os.path.join(d, filename_or_name)
            if os.path.exists(p):
                pix = QPixmap(p)
                if not pix.isNull():
                    self.promo_icon_cache[filename_or_name] = pix
                    return pix

        # 2. Web URL から非同期ダウンロード
        if image_url:
            threading.Thread(target=self._download_icon_async, args=(filename_or_name, image_url), daemon=True).start()

        # 3. フォールバック
        fallback_path = os.path.join(os.path.dirname(__file__), "yukiyanart_logo.jpg")
        if os.path.exists(fallback_path):
            pix = QPixmap(fallback_path)
            if not pix.isNull():
                return pix
        return QPixmap()

    def _download_icon_async(self, key, url):
        try:
            res = requests.get(url, timeout=5)
            if res.status_code == 200:
                pix = QPixmap()
                pix.loadFromData(res.content)
                if not pix.isNull():
                    self.promo_icon_cache[key] = pix
                    QTimer.singleShot(0, self.update_promo_card)
        except Exception:
            pass

    def update_promo_card(self):
        if not hasattr(self, 'promo_apps') or not self.promo_apps:
            return
        self.current_promo_idx = self.current_promo_idx % len(self.promo_apps)
        app = self.promo_apps[self.current_promo_idx]

        # アイコン取得（imageIcon URL からファイル名を抽出）
        image_url = app.get("imageIcon") or ""
        icon_filename = os.path.basename(image_url) if image_url else f"{app.get('id')}.png"
        pix = self.get_promo_pixmap(icon_filename, image_url)
        if pix and not pix.isNull():
            scaled = pix.scaled(24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.promo_icon_label.setPixmap(scaled)
        else:
            self.promo_icon_label.clear()

        cat = app.get("category", "アプリ")
        cat_style = "background-color: rgba(99, 102, 241, 0.25); color: #C7D2FE;"
        if "ゲーム" in cat:
            cat_style = "background-color: rgba(16, 185, 129, 0.25); color: #6EE7B7;"
        elif "コミュニケーション" in cat or "チャット" in cat:
            cat_style = "background-color: rgba(14, 165, 233, 0.25); color: #7DD3FC;"
        elif "思考" in cat or "アイディア" in cat:
            cat_style = "background-color: rgba(168, 85, 247, 0.25); color: #E9D5FF;"
        elif "アート" in cat:
            cat_style = "background-color: rgba(234, 179, 8, 0.25); color: #FEF08A;"
        elif "システム" in cat or "ユーティリティ" in cat or "デスクトップ" in cat:
            cat_style = "background-color: rgba(244, 63, 94, 0.25); color: #FDA4AF;"

        sub_name = app.get("subName", "")
        self.promo_title_label.setText(
            f'<b style="color:#F9FAFB; font-size:11px;">{app.get("name", "")}</b> '
            f'<span style="color:#9CA3AF; font-size:9.5px;">({sub_name})</span> '
            f'<span style="{cat_style} font-size:9px; font-weight:bold; border-radius:3px; padding:1px 5px;">{cat}</span>'
        )
        self.adjust_promo_text()
        self.btn_promo_cta.setToolTip(f'{app.get("name", "")} を開く')

    def rotate_promo(self, step=1):
        if not hasattr(self, 'promo_apps') or not self.promo_apps:
            return
        self.current_promo_idx = (self.current_promo_idx + step) % len(self.promo_apps)
        self.update_promo_card()

    def open_current_promo_url(self):
        if not hasattr(self, 'promo_apps') or not self.promo_apps:
            return
        app = self.promo_apps[self.current_promo_idx]
        app_id = app.get("id", "")
        url = f"https://yukiyanart-feedback-hub.web.app/?app_id={app_id}"
        QDesktopServices.openUrl(QUrl(url))

    def open_migration_guide(self):
        dialog = DataMigrationHelpDialog(self)
        dialog.exec()

    def on_cloud_backup_clicked(self):
        QMessageBox.information(
            self,
            "クラウド同期機能停止のお知らせ",
            "【セキュリティ保護のためクラウド同期は停止されています】\n\n"
            "外部サーバーへの機密データ平文送信リスクを排除するため、Firestore同期は無効化されています。\n"
            "安全なデータのバックアップには「📤 登録データをCSV出力(バックアップ)」をご利用ください。\n\n"
            "※ 今後、安全な完全オフライン暗号化QRコード連携へ移行予定です。"
        )

    def on_cloud_restore_clicked(self):
        QMessageBox.information(
            self,
            "クラウド同期機能停止のお知らせ",
            "【セキュリティ保護のためクラウド同期は停止されています】\n\n"
            "外部サーバーへの機密データ平文送信リスクを排除するため、Firestore同期は無効化されています。\n"
            "安全なデータの復元・移行には「📥 CSV一括取り込み」をご利用ください。"
        )

    def update_autostart_button_style(self):
        enabled = is_autostart_enabled()
        if enabled:
            self.btn_autostart.setText("⚙️ PC起動時自動スタート: ON")
            self.btn_autostart.setStyleSheet("background-color: #059669; color: white; font-weight: bold; padding: 4px 10px;")
            self.btn_autostart.setToolTip("クリックするとPC起動時の自動常駐を無効化(OFF)にします。")
        else:
            self.btn_autostart.setText("⚙️ PC起動時自動スタート: OFF")
            self.btn_autostart.setStyleSheet("background-color: #4B5563; color: white; padding: 4px 10px;")
            self.btn_autostart.setToolTip("クリックするとPC起動時に自動でタスクバー右下に常駐スタート(ON)します。")

    def toggle_autostart(self):
        current_state = is_autostart_enabled()
        new_state = not current_state
        success = set_autostart(new_state)
        if success:
            self.update_autostart_button_style()
            msg = "【PC起動時の自動常駐: ON】に設定しました。\nパソコンの起動時に自動でタスクバー右下に常駐スタートします。" if new_state else "【PC起動時の自動常駐: OFF】に設定しました。\n必要な時にダブルクリックで手動起動してください。"
            QMessageBox.information(self, "設定変更完了", msg)
        else:
            QMessageBox.warning(self, "設定エラー", "スタートアップ設定の変更に失敗しました。")

    def open_master_pin_dialog(self):
        is_init = not self.vault.firebase.is_pin_set()
        dialog = MasterPinSettingDialog(self.vault.firebase, is_initial=is_init, parent=self)
        dialog.exec()

    def export_csv_template(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "CSV一括取込用の雛形データを出力保存", "import_template.csv", "CSV Files (*.csv)")
        if file_path:
            headers = [
                "会社名", "製品名1/別名1", "製品名2/別名2", "ID", "パスワード", "セキュリティレベル",
                "第3項目タイトル", "第3項目文字列", "第4項目タイトル", "第4項目文字列",
                "備考", "秘密の質問", "秘密の答え", "カテゴリー", "URL"
            ]
            sample_row = [
                "サンプル株式会社 (記入例)", "サンプル製品名1", "製品名別名2",
                "sample_user_id@example.com", "SamplePass2026!", "1",
                "契約番号", "C12345678", "法人コード", "CORP-9988",
                "ここに備考メモを記入", "秘密の質問サンプル", "秘密の答えサンプル",
                "一般", "https://example.com"
            ]
            with open(file_path, "w", encoding="utf-8-sig", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerow(sample_row)
            QMessageBox.information(self, "雛形出力完了", f"CSV一括取込用の雛形データ（新フォーマット・記入例1行付き）を出力しました:\n\n{file_path}")

    def export_all_accounts_csv(self):
        if not self.vault.accounts:
            QMessageBox.warning(self, "出力エラー", "出力する登録データが存在しません。")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "登録データのCSVバックアップ出力", "my_passwords_backup.csv", "CSV Files (*.csv)")
        if file_path:
            count = self.vault.export_accounts_to_csv(file_path)
            QMessageBox.information(self, "バックアップ完了", f"現在登録されている {count} 件のデータをCSV出力しました:\n\n{file_path}")

    def refresh_table(self):
        self.table.setRowCount(0)
        for acc in self.vault.accounts:
            row = self.table.rowCount()
            self.table.insertRow(row)

            sec_level = acc.get("security_level", 1)
            sec_text = "🟢 セキュリティ：低 (即表示)" if sec_level == 1 else "🔒 セキュリティ：高 (要認証)"

            display_name = acc.get("name", "")
            aliases = [a for a in [acc.get("alias1"), acc.get("alias2")] if a]
            if aliases:
                display_name += f" ({', '.join(aliases)})"

            has_logo = "🖼️ あり" if acc.get("logo_image") else "なし"

            notes_info = []
            if acc.get("field1_name") and acc.get("field1_value"):
                notes_info.append(f"{acc.get('field1_name')}:{acc.get('field1_value')}")
            if acc.get("field2_name") and acc.get("field2_value"):
                notes_info.append(f"{acc.get('field2_name')}:{acc.get('field2_value')}")
            if acc.get("notes"):
                notes_info.append(acc.get("notes"))
            if acc.get("sec_question"):
                notes_info.append(f"Q:{acc.get('sec_question')}")

            has_notes = " / ".join(notes_info) if notes_info else "なし"

            item_name = QTableWidgetItem(display_name)
            item_logo = QTableWidgetItem(has_logo)
            item_user = QTableWidgetItem(acc.get("username", ""))
            item_sec = QTableWidgetItem(sec_text)
            item_notes = QTableWidgetItem(has_notes)

            if acc.get("logo_image"):
                item_logo.setForeground(QColor("#059669"))
                item_logo.setFont(QFont("Segoe UI", 9, QFont.Bold))

            if sec_level == 3:
                item_sec.setForeground(QColor("#D97706"))

            self.table.setItem(row, 0, item_name)
            self.table.setItem(row, 1, item_logo)
            self.table.setItem(row, 2, item_user)
            self.table.setItem(row, 3, item_sec)
            self.table.setItem(row, 4, item_notes)

            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(2, 2, 2, 2)
            action_layout.setSpacing(4)

            btn_edit = QPushButton("✏️ 編集")
            btn_edit.setStyleSheet("background-color: #0078D4; color: white; padding: 2px 8px; font-weight: bold;")
            acc_data = acc
            btn_edit.clicked.connect(lambda _, a=acc_data: self.edit_acc(a))

            btn_delete = QPushButton("削除")
            btn_delete.setStyleSheet("background-color: #EF4444; color: white; padding: 2px 8px;")
            acc_id = acc.get("id")
            btn_delete.clicked.connect(lambda _, a_id=acc_id: self.delete_acc(a_id))

            action_layout.addWidget(btn_edit)
            action_layout.addWidget(btn_delete)
            self.table.setCellWidget(row, 5, action_widget)

    def edit_acc(self, acc_data: dict):
        overlay_cb = self.overlay.show_overlay_for_register if self.overlay else None
        dialog = AccountAddDialog(edit_data=acc_data, overlay_callback=overlay_cb, parent=self)
        if dialog.exec() == QDialog.Accepted:
            new_data = dialog.get_data()
            if new_data["name"]:
                acc_data["name"] = new_data["name"]
                acc_data["username"] = new_data["username"]
                acc_data["password"] = new_data["password"]
                acc_data["security_level"] = new_data["security_level"]
                acc_data["category"] = new_data["category"]
                acc_data["url"] = new_data["url"]
                acc_data["notes"] = new_data["notes"]
                acc_data["sec_question"] = new_data["sec_question"]
                acc_data["sec_answer"] = new_data["sec_answer"]
                acc_data["alias1"] = new_data["alias1"]
                acc_data["alias2"] = new_data["alias2"]
                acc_data["field1_name"] = new_data["field1_name"]
                acc_data["field1_value"] = new_data["field1_value"]
                acc_data["field2_name"] = new_data["field2_name"]
                acc_data["field2_value"] = new_data["field2_value"]

                if new_data["logo_image"]:
                    acc_data["logo_image"] = new_data["logo_image"]

                aliases = [new_data["name"].lower()]
                if new_data["alias1"]:
                    aliases.append(new_data["alias1"].lower())
                if new_data["alias2"]:
                    aliases.append(new_data["alias2"].lower())
                if new_data["field1_name"]:
                    aliases.append(new_data["field1_name"].lower())
                if new_data["field2_name"]:
                    aliases.append(new_data["field2_name"].lower())

                acc_data["aliases"] = aliases

                self.vault.save_vault()
                self.refresh_table()

    def open_password_generator_dialog(self):
        from password_generator_dialog import PasswordGeneratorDialog
        dialog = PasswordGeneratorDialog(parent=self, register_callback=self.on_generator_register)
        dialog.exec()

    def on_generator_register(self, pw: str):
        self.open_add_dialog(initial_password=pw)

    def open_add_dialog(self, initial_name: str = "", logo_b64: str = "", initial_password: str = ""):
        overlay_cb = self.overlay.show_overlay_for_register if self.overlay else None
        dialog = AccountAddDialog(initial_name=initial_name, logo_b64=logo_b64, initial_password=initial_password, overlay_callback=overlay_cb, parent=self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            if data["name"]:
                self.vault.add_account(
                    name=data["name"],
                    username=data["username"],
                    password=data["password"],
                    security_level=data["security_level"],
                    category=data["category"],
                    url=data["url"],
                    notes=data["notes"],
                    sec_question=data["sec_question"],
                    sec_answer=data["sec_answer"],
                    alias1=data["alias1"],
                    alias2=data["alias2"],
                    logo_image=data["logo_image"],
                    field1_name=data["field1_name"],
                    field1_value=data["field1_value"],
                    field2_name=data["field2_name"],
                    field2_value=data["field2_value"]
                )
                self.refresh_table()

    def import_csv(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "CSVファイルの取り込み", "", "CSV Files (*.csv)")
        if file_path:
            count = self.vault.import_csv(file_path)
            QMessageBox.information(self, "インポート完了", f"{count} 件のアカウント情報をCSVから読み込みました。")
            self.refresh_table()

    def delete_acc(self, acc_id: str):
        self.vault.delete_account(acc_id)
        self.refresh_table()

    def trigger_search(self):
        self.hide()
        if self.overlay:
            self.overlay.smart_search()
