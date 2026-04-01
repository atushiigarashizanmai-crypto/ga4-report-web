"""アプリケーション起動スクリプト — Thonny 対応"""
import os
import sys
from pathlib import Path

# Thonny はカレントディレクトリがホームになることがあるため、
# このファイルの場所を基準にする
_here = Path(__file__).resolve().parent
os.chdir(_here)
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

from app import create_app

config_name = os.environ.get("FLASK_ENV", "development")
app = create_app(config_name)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    print("=" * 50)
    print("  GA4 レポート AI システム")
    print(f"  ブラウザで開く → http://127.0.0.1:{port}")
    print(f"  ユーザー名: admin")
    print(f"  パスワード: password")
    print("  停止: Thonnyの停止ボタン（赤い四角）")
    print("=" * 50)
    # use_reloader=False が重要: Thonny では reloader が競合する
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False)
