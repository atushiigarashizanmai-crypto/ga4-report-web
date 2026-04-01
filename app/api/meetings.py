"""打ち合わせ API"""
import uuid
from flask import Blueprint, request, jsonify
from flask_login import login_required
from ..models import db, Meeting, MeetingRequest

meetings_api = Blueprint("meetings_api", __name__)


@meetings_api.route("/clients/<client_id>/meetings", methods=["GET"])
@login_required
def list_meetings(client_id):
    meetings = Meeting.query.filter_by(client_id=client_id)\
        .order_by(Meeting.meeting_date.desc()).all()
    return jsonify([m.to_dict() for m in meetings])


@meetings_api.route("/clients/<client_id>/meetings", methods=["POST"])
@login_required
def create_meeting(client_id):
    data = request.get_json(force=True)
    meeting = Meeting(
        meeting_id=data.get("meeting_id") or str(uuid.uuid4()),
        client_id=client_id,
        meeting_date=data["meeting_date"],
        summary=data.get("summary"),
        notes=data.get("notes"),
        hypothesis=data.get("hypothesis"),
        decision_summary=data.get("decision_summary"),
        next_check_point=data.get("next_check_point"),
        priority_theme=data.get("priority_theme"),
    )
    db.session.add(meeting)

    # 要望があれば追加
    for req_data in data.get("requests", []):
        req = MeetingRequest(
            request_id=req_data.get("request_id") or str(uuid.uuid4()),
            meeting_id=meeting.meeting_id,
            client_id=client_id,
            title=req_data["title"],
            detail=req_data.get("detail"),
            priority=req_data.get("priority"),
            related_pages=req_data.get("related_pages"),
            related_kpis=req_data.get("related_kpis"),
            status=req_data.get("status", "未対応"),
        )
        db.session.add(req)

    db.session.commit()
    return jsonify(meeting.to_dict()), 201


@meetings_api.route("/clients/<client_id>/meetings/<meeting_id>", methods=["GET"])
@login_required
def get_meeting(client_id, meeting_id):
    meeting = Meeting.query.get(meeting_id)
    if not meeting or meeting.client_id != client_id:
        return jsonify({"error": "打ち合わせが見つかりません"}), 404
    return jsonify(meeting.to_dict())


@meetings_api.route("/clients/<client_id>/meetings/<meeting_id>", methods=["PUT"])
@login_required
def update_meeting(client_id, meeting_id):
    meeting = Meeting.query.get(meeting_id)
    if not meeting or meeting.client_id != client_id:
        return jsonify({"error": "打ち合わせが見つかりません"}), 404

    data = request.get_json(force=True)
    for key in ("meeting_date", "summary", "notes", "hypothesis",
                "decision_summary", "next_check_point", "priority_theme"):
        if key in data:
            setattr(meeting, key, data[key])
    db.session.commit()
    return jsonify(meeting.to_dict())


@meetings_api.route("/clients/<client_id>/meetings/<meeting_id>", methods=["DELETE"])
@login_required
def delete_meeting(client_id, meeting_id):
    meeting = Meeting.query.get(meeting_id)
    if not meeting or meeting.client_id != client_id:
        return jsonify({"error": "打ち合わせが見つかりません"}), 404
    db.session.delete(meeting)
    db.session.commit()
    return jsonify({"ok": True})


@meetings_api.route("/clients/<client_id>/meetings/<meeting_id>/requests", methods=["POST"])
@login_required
def add_requests(client_id, meeting_id):
    """要望を一括追加"""
    meeting = Meeting.query.get(meeting_id)
    if not meeting or meeting.client_id != client_id:
        return jsonify({"error": "打ち合わせが見つかりません"}), 404

    data = request.get_json(force=True)
    added = []
    for req_data in data.get("requests", []):
        req = MeetingRequest(
            request_id=req_data.get("request_id") or str(uuid.uuid4()),
            meeting_id=meeting_id,
            client_id=client_id,
            title=req_data["title"],
            detail=req_data.get("detail"),
            priority=req_data.get("priority"),
            related_pages=req_data.get("related_pages"),
            related_kpis=req_data.get("related_kpis"),
            status=req_data.get("status", "未対応"),
        )
        db.session.add(req)
        added.append(req)
    db.session.commit()
    return jsonify({"ok": True, "added": len(added)})
