"""グラフデータ API"""
from flask import Blueprint, request, jsonify
from flask_login import login_required
from ..models import db, MonthlyReport

graph_api = Blueprint("graph_api", __name__)

METRIC_COLUMNS = {
    "sessions": "sessions",
    "pageviews": "pageviews",
    "cv_count": "cv_count",
    "cv_rate": "cv_rate",
    "pages_per_session": "pages_per_session",
    "bounce_rate": "bounce_rate",
    "avg_session_duration_sec": "avg_session_duration_sec",
}

METRIC_LABELS = {
    "sessions": "セッション",
    "pageviews": "表示回数",
    "cv_count": "お問い合わせ完了数",
    "cv_rate": "CV率",
    "pages_per_session": "セッションあたりPV",
    "bounce_rate": "直帰率",
    "avg_session_duration_sec": "平均セッション時間",
}


@graph_api.route("/clients/<client_id>/graph", methods=["GET"])
@login_required
def get_graph_data(client_id):
    metric = request.args.get("metric", "sessions")
    period = request.args.get("period", "12")

    if metric not in METRIC_COLUMNS:
        return jsonify({"error": f"不明な指標: {metric}"}), 400

    query = MonthlyReport.query.filter_by(client_id=client_id)\
        .order_by(MonthlyReport.year_month.asc())

    if period != "all":
        try:
            limit = int(period)
            # 最新 N 件を取得するため、降順で取ってから反転
            reports = MonthlyReport.query.filter_by(client_id=client_id)\
                .order_by(MonthlyReport.year_month.desc()).limit(limit).all()
            reports.reverse()
        except ValueError:
            reports = query.all()
    else:
        reports = query.all()

    col = METRIC_COLUMNS[metric]
    data_points = []
    prev_val = None
    for r in reports:
        val = getattr(r, col)
        diff = None
        if val is not None and prev_val is not None:
            diff = round(val - prev_val, 2)
        data_points.append({
            "year_month": r.year_month,
            "value": val,
            "diff": diff,
        })
        prev_val = val

    return jsonify({
        "metric": metric,
        "label": METRIC_LABELS.get(metric, metric),
        "period": period,
        "data": data_points,
    })
