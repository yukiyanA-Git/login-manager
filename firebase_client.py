import sys
import os
import json
import requests
import hashlib
from typing import Dict, List, Optional

def get_persistent_data_dir() -> str:
    appdata = os.getenv('APPDATA')
    if appdata:
        data_dir = os.path.join(appdata, "LoginManager")
    else:
        data_dir = os.path.expanduser("~/.login_manager")
    os.makedirs(data_dir, exist_ok=True)
    return data_dir

CONFIG_FILE = os.path.join(get_persistent_data_dir(), "firebase_config.json")

class FirebaseClient:
    def __init__(self):
        self.enabled = True
        self.project_id = "login-manager-official"
        self.user_email = ""
        self.user_id = ""
        self.master_pin_hash = ""
        self.master_pin_hint = ""
        self.load_config()

    def _hash_pin(self, pin_str: str) -> str:
        return hashlib.sha256(pin_str.strip().encode("utf-8")).hexdigest()

    def is_pin_set(self) -> bool:
        return bool(self.master_pin_hash)

    def load_config(self):
        if not os.path.exists(CONFIG_FILE):
            default_config = {
                "enabled": False,
                "project_id": "login-manager-official",
                "master_pin_hash": "",
                "master_pin_hint": "",
                "notes": "ローカル安全保存モード (Firestore同期停止中 / 暗号化QRコード連携へ移行予定)"
            }
            try:
                with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                    json.dump(default_config, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"Firebase config notice: {e}")
            return

        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.enabled = False  # Cloud sync disabled for privacy and security
                self.project_id = data.get("project_id", "login-manager-official")
                self.user_email = ""
                self.user_id = ""
                loaded_hash = data.get("master_pin_hash", "")
                # Disallow legacy default PIN "1234"
                if loaded_hash == self._hash_pin("1234"):
                    self.master_pin_hash = ""
                    self.master_pin_hint = ""
                else:
                    self.master_pin_hash = loaded_hash
                    self.master_pin_hint = data.get("master_pin_hint", "")
        except Exception as e:
            print(f"Error loading Firebase config: {e}")
            self.master_pin_hash = ""
            self.master_pin_hint = ""

    def save_master_pin(self, new_pin: str, hint: str = ""):
        self.master_pin_hash = self._hash_pin(new_pin)
        if hint:
            self.master_pin_hint = hint.strip()
        data = {
            "enabled": False,
            "project_id": self.project_id,
            "master_pin_hash": self.master_pin_hash,
            "master_pin_hint": self.master_pin_hint,
            "notes": "ローカル安全保存モード (Firestore同期停止中 / 暗号化QRコード連携へ移行予定)"
        }
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Error saving master PIN config: {e}")

    def verify_master_pin(self, typed_pin: str) -> bool:
        if not self.master_pin_hash or not typed_pin:
            return False
        typed_hash = self._hash_pin(typed_pin)
        return typed_hash == self.master_pin_hash

    def fetch_from_cloud(self) -> Optional[List[Dict]]:
        return None

    def sync_to_cloud(self, accounts: List[Dict]) -> bool:
        return False

    def sync_to_cloud_ondemand(self, email: str, pin: str, accounts: List[Dict]) -> (bool, str):
        """Cloud sync is disabled for security and privacy. Directs users to CSV backup or offline QR code."""
        return False, (
            "【セキュリティ保護のためクラウド同期は停止されています】\n\n"
            "外部サーバーへの機密データ送信を防ぐため、Firestore同期は無効化されています。\n"
            "データのバックアップには安全な「CSVバックアップ出力」をご利用ください。\n"
            "（今後、完全オフラインの暗号化QRコード連携へ移行予定です）"
        )

    def fetch_from_cloud_ondemand(self, email: str, pin: str) -> (Optional[List[Dict]], str):
        """Cloud fetch is disabled for security and privacy. Directs users to CSV import."""
        return None, (
            "【セキュリティ保護のためクラウド同期は停止されています】\n\n"
            "外部サーバーへの機密データ送信を防ぐため、Firestore同期は無効化されています。\n"
            "データの復元・移行には安全な「CSVインポート」をご利用ください。"
        )
