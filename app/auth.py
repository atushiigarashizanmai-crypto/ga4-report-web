"""認証モジュール"""
from functools import wraps
from flask import Blueprint, request, jsonify, render_template, redirect, url_for, flash, current_app
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
import hashlib as _hl
# macOS の Python 3.10 では scrypt が無い場合がある → sha256 にフォールバック
if hasattr(_hl, "scrypt"):
    from werkzeug.security import generate_password_hash, check_password_hash
else:
    def generate_password_hash(password: str) -> str:
        from werkzeug.security import generate_password_hash as _gen
        return _gen(password, method="pbkdf2:sha256")

    def check_password_hash(pwhash: str, password: str) -> bool:
        from werkzeug.security import check_password_hash as _chk
        return _chk(pwhash, password)
from .models import db, User

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "ログインしてください"

auth_bp = Blueprint("auth", __name__)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def init_default_admin(app):
    """初回起動時にデフォルト管理者ユーザーを作成"""
    with app.app_context():
        if User.query.count() == 0:
            admin = User(
                username=app.config["ADMIN_USERNAME"],
                password_hash=generate_password_hash(app.config["ADMIN_PASSWORD"]),
                display_name="管理者",
                is_admin=True,
            )
            db.session.add(admin)
            db.session.commit()


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("views.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user, remember=True)
            next_page = request.args.get("next")
            return redirect(next_page or url_for("views.dashboard"))
        flash("ユーザー名またはパスワードが正しくありません", "error")
    return render_template("login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            return jsonify({"error": "管理者権限が必要です"}), 403
        return f(*args, **kwargs)
    return decorated
