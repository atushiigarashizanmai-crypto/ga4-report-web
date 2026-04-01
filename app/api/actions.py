"""施策 API"""
import uuid
from flask import Blueprint, request, jsonify
from flask_login import login_required
from ..models import db, Action, ActionRequestLink

actions_api = Blueprint("actions_api", __name__)

ACTION_TYPE_OPTIONS = [
    "SEO内部改善", "CTA改善", "導線改善", "コンテンツ追加", "コンテンツ修正",
    "デザイン改善", "採用改善", "フォーム改善", "表示速度改善", "計測改善", "その他",
]
STATUS_OPTIONS = ["未着手", "進行中", "完了", "保留", "中止"]


@actions_api.route("/clients/<client_id>/actions", methods=["GET"])
@login_required
def list_actions(client_id):
    status_filter = request.args.get("status")
    query = Action.query.filter_by(client_id=client_id)
    if status_filter:
        query = query.filter_by(status=status_filter)
    actions = query.order_by(Action.action_date.desc()).all()
    return jsonify([a.to_dict() for a in actions])


@actions_api.route("/clients/<client_id>/actions", methods=["POST"])
@login_required
def create_action(client_id):
    data = request.get_json(force=True)
    action = Action(
        action_id=data.get("action_id") or str(uuid.uuid4()),
        client_id=client_id,
        action_date=data["action_date"],
        title=data["title"],
        detail=data.get("detail"),
        target_pages=data.get("target_pages"),
        purpose=data.get("purpose"),
        expected_kpis=data.get("expected_kpis"),
        status=data.get("status", "未着手"),
        memo=data.get("memo"),
        action_type=data.get("action_type"),
        implemented_date=data.get("implemented_date"),
        expected_effect_window_days=data.get("expected_effect_window_days"),
        target_queries=data.get("target_queries"),
        target_devices=data.get("target_devices"),
        before_note=data.get("before_note"),
        after_note=data.get("after_note"),
    )
    db.session.add(action)

    for req_id in data.get("related_request_ids", []):
        db.session.add(ActionRequestLink(
            action_id=action.action_id, request_id=req_id))

    db.session.commit()
    return jsonify(action.to_dict()), 201


@actions_api.route("/clients/<client_id>/actions/<action_id>", methods=["GET"])
@login_required
def get_action(client_id, action_id):
    action = Action.query.get(action_id)
    if not action or action.client_id != client_id:
        return jsonify({"error": "施策が見つかりません"}), 404
    return jsonify(action.to_dict())


@actions_api.route("/clients/<client_id>/actions/<action_id>", methods=["PUT"])
@login_required
def update_action(client_id, action_id):
    action = Action.query.get(action_id)
    if not action or action.client_id != client_id:
        return jsonify({"error": "施策が見つかりません"}), 404

    data = request.get_json(force=True)
    updatable = [
        "action_date", "title", "detail", "target_pages", "purpose",
        "expected_kpis", "status", "memo", "action_type", "implemented_date",
        "expected_effect_window_days", "target_queries", "target_devices",
        "before_note", "after_note",
    ]
    for key in updatable:
        if key in data:
            setattr(action, key, data[key])
    db.session.commit()
    return jsonify(action.to_dict())


@actions_api.route("/clients/<client_id>/actions/<action_id>", methods=["DELETE"])
@login_required
def delete_action(client_id, action_id):
    action = Action.query.get(action_id)
    if not action or action.client_id != client_id:
        return jsonify({"error": "施策が見つかりません"}), 404
    db.session.delete(action)
    db.session.commit()
    return jsonify({"ok": True})


@actions_api.route("/clients/<client_id>/actions/<action_id>/link-requests", methods=["POST"])
@login_required
def link_requests(client_id, action_id):
    """要望を施策に紐付け"""
    action = Action.query.get(action_id)
    if not action or action.client_id != client_id:
        return jsonify({"error": "施策が見つかりません"}), 404

    data = request.get_json(force=True)
    # 既存リンク削除して入れ替え
    ActionRequestLink.query.filter_by(action_id=action_id).delete()
    for req_id in data.get("request_ids", []):
        db.session.add(ActionRequestLink(action_id=action_id, request_id=req_id))
    db.session.commit()
    return jsonify({"ok": True})
