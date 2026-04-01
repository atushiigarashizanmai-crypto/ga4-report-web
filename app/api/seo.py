"""Search Console API"""
import csv
import io
from flask import Blueprint, request, jsonify
from flask_login import login_required
from ..models import db, ScQueryReport, ScPageReport, ScImportLog

seo_api = Blueprint("seo_api", __name__)


def _parse_sc_csv(file_content, row_type):
    """Search Console CSV をパースして行リストを返す"""
    # BOM除去
    if file_content.startswith("\ufeff"):
        file_content = file_content[1:]

    reader = csv.DictReader(io.StringIO(file_content))
    rows = []
    for row in reader:
        # カラム名の正規化（日本語・英語両対応）
        normalized = {}
        for k, v in row.items():
            key = k.strip().lower().replace(" ", "_")
            # クエリ系
            if key in ("query", "queries", "top_queries", "search_query",
                       "上位のクエリ", "検索キーワード", "クエリ"):
                normalized["query"] = v.strip()
            # ページ系
            elif key in ("page", "pages", "top_pages", "上位のページ", "ページ"):
                normalized["page"] = v.strip()
            # 数値系
            elif key in ("clicks", "クリック数", "クリック"):
                normalized["clicks"] = _safe_float(v)
            elif key in ("impressions", "表示回数"):
                normalized["impressions"] = _safe_float(v)
            elif key in ("ctr", "ctr（%）", "クリック率"):
                val = _safe_float(v.replace("%", ""))
                normalized["ctr"] = val
            elif key in ("position", "平均掲載順位", "掲載順位"):
                normalized["position"] = _safe_float(v)
        if normalized.get(row_type):
            rows.append(normalized)
    return rows


def _safe_float(v):
    try:
        return float(v.replace(",", "").strip())
    except (ValueError, AttributeError):
        return None


@seo_api.route("/clients/<client_id>/seo/<year_month>", methods=["GET"])
@login_required
def get_seo_data(client_id, year_month):
    queries = ScQueryReport.query.filter_by(
        client_id=client_id, year_month=year_month)\
        .order_by(ScQueryReport.clicks.desc()).limit(50).all()
    pages = ScPageReport.query.filter_by(
        client_id=client_id, year_month=year_month)\
        .order_by(ScPageReport.clicks.desc()).limit(50).all()
    logs = ScImportLog.query.filter_by(
        client_id=client_id, year_month=year_month).all()
    return jsonify({
        "queries": [q.to_dict() for q in queries],
        "pages": [p.to_dict() for p in pages],
        "import_logs": [l.to_dict() for l in logs],
    })


@seo_api.route("/clients/<client_id>/seo/<year_month>/import-query", methods=["POST"])
@login_required
def import_query_csv(client_id, year_month):
    if "csv" not in request.files:
        return jsonify({"error": "CSVファイルが必要です"}), 400

    content = request.files["csv"].read().decode("utf-8-sig")
    rows = _parse_sc_csv(content, "query")
    if not rows:
        return jsonify({"error": "クエリデータが見つかりません"}), 400

    # 既存データ削除して入れ替え
    ScQueryReport.query.filter_by(client_id=client_id, year_month=year_month).delete()
    for row in rows:
        db.session.add(ScQueryReport(
            client_id=client_id, year_month=year_month,
            query=row["query"], clicks=row.get("clicks"),
            impressions=row.get("impressions"), ctr=row.get("ctr"),
            position=row.get("position"),
        ))

    period_start = request.form.get("period_start")
    period_end = request.form.get("period_end")
    db.session.add(ScImportLog(
        client_id=client_id, year_month=year_month,
        import_type="query", source_csv_path=request.files["csv"].filename,
        row_count=len(rows), period_start=period_start, period_end=period_end,
    ))
    db.session.commit()
    return jsonify({"ok": True, "imported": len(rows)})


@seo_api.route("/clients/<client_id>/seo/<year_month>/import-page", methods=["POST"])
@login_required
def import_page_csv(client_id, year_month):
    if "csv" not in request.files:
        return jsonify({"error": "CSVファイルが必要です"}), 400

    content = request.files["csv"].read().decode("utf-8-sig")
    rows = _parse_sc_csv(content, "page")
    if not rows:
        return jsonify({"error": "ページデータが見つかりません"}), 400

    ScPageReport.query.filter_by(client_id=client_id, year_month=year_month).delete()
    for row in rows:
        db.session.add(ScPageReport(
            client_id=client_id, year_month=year_month,
            page=row["page"], clicks=row.get("clicks"),
            impressions=row.get("impressions"), ctr=row.get("ctr"),
            position=row.get("position"),
        ))

    period_start = request.form.get("period_start")
    period_end = request.form.get("period_end")
    db.session.add(ScImportLog(
        client_id=client_id, year_month=year_month,
        import_type="page", source_csv_path=request.files["csv"].filename,
        row_count=len(rows), period_start=period_start, period_end=period_end,
    ))
    db.session.commit()
    return jsonify({"ok": True, "imported": len(rows)})
