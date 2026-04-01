"""管理 API"""
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required
from ..auth import admin_required
from ..models import db

admin_api = Blueprint("admin_api", __name__)


@admin_api.route("/admin/backups", methods=["GET"])
@login_required
@admin_required
def list_backups():
    backup_dir = Path(current_app.config["DATA_FOLDER"]) / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    backups = []
    for f in sorted(backup_dir.glob("*.sql"), reverse=True):
        backups.append({
            "filename": f.name,
            "size": f.stat().st_size,
            "created_at": datetime.fromtimestamp(
                f.stat().st_mtime, tz=timezone.utc).isoformat(),
        })
    return jsonify(backups)


@admin_api.route("/admin/backups", methods=["POST"])
@login_required
@admin_required
def create_backup():
    """データベースバックアップ作成（SQLite のみ対応）"""
    db_url = current_app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if not db_url.startswith("sqlite"):
        return jsonify({"error": "PostgreSQL ではRailwayの自動バックアップを使用してください"}), 400

    db_path = db_url.replace("sqlite:///", "")
    if not os.path.exists(db_path):
        return jsonify({"error": "データベースファイルが見つかりません"}), 404

    backup_dir = Path(current_app.config["DATA_FOLDER"]) / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"backup_{ts}.db"
    shutil.copy2(db_path, str(backup_path))
    return jsonify({"ok": True, "filename": backup_path.name,
                    "size": backup_path.stat().st_size})


@admin_api.route("/admin/check-openai", methods=["POST"])
@login_required
def check_openai():
    """OpenAI API 接続確認"""
    api_key = current_app.config.get("OPENAI_API_KEY")
    if not api_key:
        return jsonify({"ok": False, "reason": "OPENAI_API_KEY が設定されていません"})
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        models = ["gpt-5.4", "gpt-5-mini", "gpt-4.1-mini"]
        for model in models:
            try:
                resp = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": "ping"}],
                    max_tokens=5,
                )
                return jsonify({"ok": True, "model": model,
                                "message": "接続成功"})
            except Exception:
                continue
        return jsonify({"ok": False, "reason": "利用可能なモデルが見つかりません"})
    except ImportError:
        return jsonify({"ok": False, "reason": "openai パッケージが未インストールです"})
    except Exception as e:
        return jsonify({"ok": False, "reason": str(e)})
