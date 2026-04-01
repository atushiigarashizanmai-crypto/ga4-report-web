"""月次レポート API"""
import hashlib
import json
import os
from pathlib import Path
from flask import Blueprint, request, jsonify, current_app, send_file
from flask_login import login_required
from ..models import (db, Client, MonthlyReport, MonthlyDevice,
                      MonthlyChannel, MonthlyTopPage, AiOutput)

monthly_api = Blueprint("monthly_api", __name__)


@monthly_api.route("/clients/<client_id>/monthly", methods=["GET"])
@login_required
def list_monthly(client_id):
    reports = MonthlyReport.query.filter_by(client_id=client_id)\
        .order_by(MonthlyReport.year_month.desc()).all()
    return jsonify([{"year_month": r.year_month, "sessions": r.sessions,
                     "pageviews": r.pageviews, "cv_count": r.cv_count}
                    for r in reports])


@monthly_api.route("/clients/<client_id>/monthly/<year_month>", methods=["GET"])
@login_required
def get_monthly(client_id, year_month):
    report = MonthlyReport.query.filter_by(
        client_id=client_id, year_month=year_month).first()
    if not report:
        return jsonify({"error": "データがありません"}), 404
    return jsonify(report.to_dict())


@monthly_api.route("/clients/<client_id>/monthly/<year_month>/extract", methods=["POST"])
@login_required
def extract_pdf(client_id, year_month):
    """PDF をアップロードして GA4 データを抽出"""
    client = Client.query.get(client_id)
    if not client:
        return jsonify({"error": "顧客が見つかりません"}), 404

    if "pdf" not in request.files:
        return jsonify({"error": "PDFファイルが必要です"}), 400

    pdf_file = request.files["pdf"]
    upload_dir = Path(current_app.config["UPLOAD_FOLDER"]) / client_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = upload_dir / f"{year_month}.pdf"
    pdf_file.save(str(pdf_path))

    try:
        from ..services.pdf_extractor import extract_ga4_pdf
        result = extract_ga4_pdf(str(pdf_path), client_id, year_month)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"PDF抽出エラー: {str(e)}"}), 500


@monthly_api.route("/clients/<client_id>/monthly/<year_month>/import", methods=["POST"])
@login_required
def import_monthly(client_id, year_month):
    """抽出済みデータ（JSON）を DB に保存"""
    data = request.get_json(force=True)
    metrics = data.get("metrics", {})

    # 既存レポートの更新 or 新規作成
    report = MonthlyReport.query.filter_by(
        client_id=client_id, year_month=year_month).first()
    if report:
        # 既存の子レコード削除
        MonthlyDevice.query.filter_by(report_id=report.report_id).delete()
        MonthlyChannel.query.filter_by(report_id=report.report_id).delete()
        MonthlyTopPage.query.filter_by(report_id=report.report_id).delete()
    else:
        report = MonthlyReport(client_id=client_id, year_month=year_month)
        db.session.add(report)

    # メトリクス更新
    report.sessions = metrics.get("sessions")
    report.pageviews = metrics.get("pageviews")
    report.pages_per_session = metrics.get("pages_per_session")
    report.avg_session_duration_sec = metrics.get("avg_session_duration_sec")
    report.bounce_rate = metrics.get("bounce_rate")
    report.cv_count = metrics.get("cv_count")
    report.cv_rate = metrics.get("cv_rate")
    report.source_pdf_path = data.get("source_pdf")
    report.data_hash = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16]

    db.session.flush()

    # デバイス
    for dtype, share in data.get("device_share", {}).items():
        db.session.add(MonthlyDevice(
            report_id=report.report_id, device_type=dtype, share_percent=share))

    # チャンネル
    for ch_name, share in data.get("channel_share", {}).items():
        db.session.add(MonthlyChannel(
            report_id=report.report_id, channel_name=ch_name, share_percent=share))

    # 上位ページ
    for page in data.get("top_pages", []):
        db.session.add(MonthlyTopPage(
            report_id=report.report_id,
            page_type=page.get("page_type"),
            page_title=page.get("page_title"),
            page_path=page.get("page_path"),
            metric_name=page.get("metric_name"),
            metric_value=page.get("metric_value"),
        ))

    db.session.commit()
    return jsonify(report.to_dict()), 201


@monthly_api.route("/clients/<client_id>/monthly/<year_month>/generate", methods=["POST"])
@login_required
def generate_report(client_id, year_month):
    """AIレポート生成"""
    client = Client.query.get(client_id)
    if not client:
        return jsonify({"error": "顧客が見つかりません"}), 404

    report = MonthlyReport.query.filter_by(
        client_id=client_id, year_month=year_month).first()
    if not report:
        return jsonify({"error": "月次データがありません。先にPDFを取り込んでください"}), 404

    options = request.get_json(force=True) if request.is_json else {}
    use_openai = not options.get("no_openai", False)

    try:
        from ..services.report_generator import generate_monthly_report
        result = generate_monthly_report(client_id, year_month, use_openai=use_openai)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"レポート生成エラー: {str(e)}"}), 500


@monthly_api.route("/clients/<client_id>/monthly/<year_month>/report", methods=["GET"])
@login_required
def get_report(client_id, year_month):
    """生成済みレポート（Markdown）を取得"""
    data_dir = Path(current_app.config["DATA_FOLDER"]) / client_id / "reports"
    md_path = data_dir / f"{year_month}_report.md"
    if not md_path.exists():
        return jsonify({"error": "レポートがまだ生成されていません"}), 404
    return jsonify({
        "year_month": year_month,
        "markdown": md_path.read_text(encoding="utf-8"),
    })


@monthly_api.route("/clients/<client_id>/monthly/<year_month>/report/download", methods=["GET"])
@login_required
def download_report(client_id, year_month):
    fmt = request.args.get("format", "md")
    data_dir = Path(current_app.config["DATA_FOLDER"]) / client_id / "reports"
    md_path = data_dir / f"{year_month}_report.md"
    if not md_path.exists():
        return jsonify({"error": "レポートがまだ生成されていません"}), 404
    return send_file(str(md_path), as_attachment=True,
                     download_name=f"{client_id}_{year_month}_report.md")
