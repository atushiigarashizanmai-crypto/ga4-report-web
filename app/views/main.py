"""メインビュー（HTMLページ）"""
from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from ..models import Client, MonthlyReport

views_bp = Blueprint("views", __name__)


@views_bp.route("/")
@login_required
def dashboard():
    clients = Client.query.order_by(Client.client_name).all()
    # 各顧客の最新レポート月を取得
    client_data = []
    for c in clients:
        latest = MonthlyReport.query.filter_by(client_id=c.client_id)\
            .order_by(MonthlyReport.year_month.desc()).first()
        client_data.append({
            "client": c,
            "latest_month": latest.year_month if latest else None,
            "latest_sessions": latest.sessions if latest else None,
            "latest_cv": latest.cv_count if latest else None,
        })
    return render_template("dashboard.html", client_data=client_data)


@views_bp.route("/clients/new")
@login_required
def new_client():
    return render_template("client/setup.html", client=None, is_new=True)


@views_bp.route("/clients/<client_id>/setup")
@login_required
def client_setup(client_id):
    client = Client.query.get_or_404(client_id)
    return render_template("client/setup.html", client=client, is_new=False)


@views_bp.route("/clients/<client_id>/monthly")
@login_required
def client_monthly(client_id):
    client = Client.query.get_or_404(client_id)
    return render_template("client/monthly.html", client=client)


@views_bp.route("/clients/<client_id>/graph")
@login_required
def client_graph(client_id):
    client = Client.query.get_or_404(client_id)
    return render_template("client/graph.html", client=client)


@views_bp.route("/clients/<client_id>/seo")
@login_required
def client_seo(client_id):
    client = Client.query.get_or_404(client_id)
    return render_template("client/seo.html", client=client)


@views_bp.route("/clients/<client_id>/meetings")
@login_required
def client_meetings(client_id):
    client = Client.query.get_or_404(client_id)
    return render_template("client/meetings.html", client=client)


@views_bp.route("/clients/<client_id>/actions")
@login_required
def client_actions(client_id):
    client = Client.query.get_or_404(client_id)
    return render_template("client/actions.html", client=client)


@views_bp.route("/admin/backups")
@login_required
def admin_backups():
    return render_template("admin/backups.html")
