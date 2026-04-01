"""アプリケーション設定"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-me")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # アップロード設定
    UPLOAD_FOLDER = str(BASE_DIR / "uploads")
    DATA_FOLDER = str(BASE_DIR / "data")
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_UPLOAD_SIZE_MB", "50")) * 1024 * 1024

    # OpenAI
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
    OPENAI_MODELS = ["gpt-5.4", "gpt-5-mini", "gpt-4.1-mini"]

    # タイムゾーン
    TIMEZONE = os.environ.get("TIMEZONE", "Asia/Tokyo")

    # 認証
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "password")

    # Playwright
    PLAYWRIGHT_ENABLED = os.environ.get("PLAYWRIGHT_ENABLED", "false").lower() == "true"

    # デフォルト設定
    DEFAULT_PROMPT_STYLE = "やさしく分かりやすい"
    DEFAULT_PROPOSAL_STRENGTH = "medium"
    DEFAULT_MAX_TOP_PAGES = 10
    DEFAULT_ACTION_LOOKBACK_DAYS = 90
    DEFAULT_MEETING_LOOKBACK_DAYS = 180
    DEFAULT_PAGE_AUDIT_MAX_URLS = 5


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'data' / 'app.db'}"
    )


class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "")

    @staticmethod
    def init_app(app):
        # Railway の PostgreSQL URL は postgres:// で始まるが SQLAlchemy は postgresql:// が必要
        db_url = app.config.get("SQLALCHEMY_DATABASE_URI", "")
        if db_url.startswith("postgres://"):
            app.config["SQLALCHEMY_DATABASE_URI"] = db_url.replace(
                "postgres://", "postgresql://", 1
            )


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}
