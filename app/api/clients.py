"""顧客 API"""
import uuid
from flask import Blueprint, request, jsonify
from flask_login import login_required
from ..models import db, Client

clients_api = Blueprint("clients_api", __name__)


@clients_api.route("/clients", methods=["GET"])
@login_required
def list_clients():
    clients = Client.query.order_by(Client.client_name).all()
    return jsonify([c.to_dict() for c in clients])


@clients_api.route("/clients", methods=["POST"])
@login_required
def create_client():
    data = request.get_json(force=True)
    client_id = data.get("client_id") or f"{uuid.uuid4().hex[:3].upper()}"
    if Client.query.get(client_id):
        return jsonify({"error": "この顧客IDは既に存在します"}), 409
    client = Client(
        client_id=client_id,
        client_name=data.get("client_name", ""),
        industry=data.get("industry"),
        site_type=data.get("site_type"),
        site_url=data.get("site_url"),
        business_summary=data.get("business_summary"),
        target_users=data.get("target_users"),
        main_kpis=data.get("main_kpis"),
        primary_kpi=data.get("primary_kpi"),
        cv_labels=data.get("cv_labels"),
        important_pages=data.get("important_pages"),
        preferred_tone=data.get("preferred_tone"),
        proposal_strength=data.get("proposal_strength", "medium"),
        focus_points=data.get("focus_points"),
        forbidden_phrases=data.get("forbidden_phrases"),
        preferred_phrases=data.get("preferred_phrases"),
        page_roles=data.get("page_roles"),
        seo_keywords=data.get("seo_keywords"),
        seo_support_keywords=data.get("seo_support_keywords"),
        competitor_urls=data.get("competitor_urls"),
        seo_focus_pages=data.get("seo_focus_pages"),
    )
    db.session.add(client)
    db.session.commit()
    return jsonify(client.to_dict()), 201


@clients_api.route("/clients/<client_id>", methods=["GET"])
@login_required
def get_client(client_id):
    client = Client.query.get(client_id)
    if not client:
        return jsonify({"error": "顧客が見つかりません"}), 404
    return jsonify(client.to_dict())


@clients_api.route("/clients/<client_id>", methods=["PUT"])
@login_required
def update_client(client_id):
    client = Client.query.get(client_id)
    if not client:
        return jsonify({"error": "顧客が見つかりません"}), 404
    data = request.get_json(force=True)
    updatable = [
        "client_name", "industry", "site_type", "site_url", "business_summary",
        "target_users", "main_kpis", "primary_kpi", "cv_labels", "important_pages",
        "preferred_tone", "proposal_strength", "focus_points", "forbidden_phrases",
        "preferred_phrases", "page_roles", "seo_keywords", "seo_support_keywords",
        "competitor_urls", "seo_focus_pages",
    ]
    for key in updatable:
        if key in data:
            setattr(client, key, data[key])
    db.session.commit()
    return jsonify(client.to_dict())


@clients_api.route("/clients/<client_id>", methods=["DELETE"])
@login_required
def delete_client(client_id):
    client = Client.query.get(client_id)
    if not client:
        return jsonify({"error": "顧客が見つかりません"}), 404
    db.session.delete(client)
    db.session.commit()
    return jsonify({"ok": True})
