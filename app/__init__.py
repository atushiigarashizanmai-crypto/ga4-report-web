"""Flask アプリケーション ファクトリ"""
import os
from pathlib import Path
from flask import Flask
from .config import config_map
from .models import db
from .auth import login_manager, auth_bp, init_default_admin


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_map.get(config_name, config_map["development"]))

    # Production 初期化フック
    cfg_cls = config_map.get(config_name)
    if hasattr(cfg_cls, "init_app"):
        cfg_cls.init_app(app)

    # ディレクトリ作成
    for folder in (app.config["UPLOAD_FOLDER"], app.config["DATA_FOLDER"]):
        Path(folder).mkdir(parents=True, exist_ok=True)

    # 拡張初期化
    db.init_app(app)
    login_manager.init_app(app)

    # Blueprint 登録
    app.register_blueprint(auth_bp)

    from .views.main import views_bp
    app.register_blueprint(views_bp)

    from .api.clients import clients_api
    app.register_blueprint(clients_api, url_prefix="/api")

    from .api.monthly import monthly_api
    app.register_blueprint(monthly_api, url_prefix="/api")

    from .api.graph import graph_api
    app.register_blueprint(graph_api, url_prefix="/api")

    from .api.seo import seo_api
    app.register_blueprint(seo_api, url_prefix="/api")

    from .api.meetings import meetings_api
    app.register_blueprint(meetings_api, url_prefix="/api")

    from .api.actions import actions_api
    app.register_blueprint(actions_api, url_prefix="/api")

    from .api.admin import admin_api
    app.register_blueprint(admin_api, url_prefix="/api")

    # DB テーブル作成 & デフォルト管理者
    with app.app_context():
        db.create_all()
        init_default_admin(app)

    return app
