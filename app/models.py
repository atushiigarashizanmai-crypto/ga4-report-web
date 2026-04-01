"""SQLAlchemy モデル定義 — 既存SQLiteスキーマ完全互換"""
from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


# ────────────────────────────────────────
# 顧客マスタ
# ────────────────────────────────────────
class Client(db.Model):
    __tablename__ = "clients"
    client_id = db.Column(db.String, primary_key=True)
    client_name = db.Column(db.String, nullable=False)
    industry = db.Column(db.String)
    site_type = db.Column(db.String)
    site_url = db.Column(db.String)
    business_summary = db.Column(db.Text)
    target_users = db.Column(db.Text)
    main_kpis = db.Column(db.Text)          # JSON array or comma-separated
    primary_kpi = db.Column(db.String)
    cv_labels = db.Column(db.Text)
    important_pages = db.Column(db.Text)     # 1行1URL
    preferred_tone = db.Column(db.String)
    proposal_strength = db.Column(db.String)
    focus_points = db.Column(db.Text)
    forbidden_phrases = db.Column(db.Text)
    preferred_phrases = db.Column(db.Text)
    page_roles = db.Column(db.Text)
    seo_keywords = db.Column(db.Text)
    seo_support_keywords = db.Column(db.Text)
    competitor_urls = db.Column(db.Text)
    seo_focus_pages = db.Column(db.Text)
    created_at = db.Column(db.String, nullable=False, default=_now_iso)
    updated_at = db.Column(db.String, nullable=False, default=_now_iso, onupdate=_now_iso)

    # リレーション
    monthly_reports = db.relationship("MonthlyReport", backref="client", lazy="dynamic",
                                      cascade="all, delete-orphan")
    meetings = db.relationship("Meeting", backref="client", lazy="dynamic",
                               cascade="all, delete-orphan")
    actions = db.relationship("Action", backref="client", lazy="dynamic",
                              cascade="all, delete-orphan")

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}


# ────────────────────────────────────────
# 月次レポート
# ────────────────────────────────────────
class MonthlyReport(db.Model):
    __tablename__ = "monthly_reports"
    __table_args__ = (db.UniqueConstraint("client_id", "year_month"),)
    report_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    client_id = db.Column(db.String, db.ForeignKey("clients.client_id"), nullable=False)
    year_month = db.Column(db.String, nullable=False)
    sessions = db.Column(db.Integer)
    pageviews = db.Column(db.Integer)
    pages_per_session = db.Column(db.Float)
    avg_session_duration_sec = db.Column(db.Integer)
    bounce_rate = db.Column(db.Float)
    cv_count = db.Column(db.Integer)
    cv_rate = db.Column(db.Float)
    source_pdf_path = db.Column(db.String)
    source_json_path = db.Column(db.String)
    data_hash = db.Column(db.String)
    created_at = db.Column(db.String, nullable=False, default=_now_iso)
    updated_at = db.Column(db.String, nullable=False, default=_now_iso, onupdate=_now_iso)

    devices = db.relationship("MonthlyDevice", backref="report", lazy="select",
                              cascade="all, delete-orphan")
    channels = db.relationship("MonthlyChannel", backref="report", lazy="select",
                               cascade="all, delete-orphan")
    top_pages = db.relationship("MonthlyTopPage", backref="report", lazy="select",
                                cascade="all, delete-orphan")

    def to_dict(self):
        d = {c.name: getattr(self, c.name) for c in self.__table__.columns}
        d["devices"] = [dev.to_dict() for dev in self.devices]
        d["channels"] = [ch.to_dict() for ch in self.channels]
        d["top_pages"] = [tp.to_dict() for tp in self.top_pages]
        return d


class MonthlyDevice(db.Model):
    __tablename__ = "monthly_devices"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    report_id = db.Column(db.Integer, db.ForeignKey("monthly_reports.report_id", ondelete="CASCADE"), nullable=False)
    device_type = db.Column(db.String, nullable=False)
    share_percent = db.Column(db.Float)

    def to_dict(self):
        return {"device_type": self.device_type, "share_percent": self.share_percent}


class MonthlyChannel(db.Model):
    __tablename__ = "monthly_channels"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    report_id = db.Column(db.Integer, db.ForeignKey("monthly_reports.report_id", ondelete="CASCADE"), nullable=False)
    channel_name = db.Column(db.String, nullable=False)
    share_percent = db.Column(db.Float)

    def to_dict(self):
        return {"channel_name": self.channel_name, "share_percent": self.share_percent}


class MonthlyTopPage(db.Model):
    __tablename__ = "monthly_top_pages"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    report_id = db.Column(db.Integer, db.ForeignKey("monthly_reports.report_id", ondelete="CASCADE"), nullable=False)
    page_type = db.Column(db.String)
    page_title = db.Column(db.String)
    page_path = db.Column(db.String)
    metric_name = db.Column(db.String)
    metric_value = db.Column(db.Float)

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns
                if c.name not in ("id", "report_id")}


# ────────────────────────────────────────
# 打ち合わせ
# ────────────────────────────────────────
class Meeting(db.Model):
    __tablename__ = "meetings"
    meeting_id = db.Column(db.String, primary_key=True)
    client_id = db.Column(db.String, db.ForeignKey("clients.client_id"), nullable=False)
    meeting_date = db.Column(db.String, nullable=False)
    summary = db.Column(db.Text)
    notes = db.Column(db.Text)
    hypothesis = db.Column(db.Text)
    decision_summary = db.Column(db.Text)
    next_check_point = db.Column(db.Text)
    priority_theme = db.Column(db.String)
    created_at = db.Column(db.String, nullable=False, default=_now_iso)
    updated_at = db.Column(db.String, nullable=False, default=_now_iso, onupdate=_now_iso)

    requests = db.relationship("MeetingRequest", backref="meeting", lazy="select",
                               cascade="all, delete-orphan")

    def to_dict(self):
        d = {c.name: getattr(self, c.name) for c in self.__table__.columns}
        d["requests"] = [r.to_dict() for r in self.requests]
        return d


class MeetingRequest(db.Model):
    __tablename__ = "meeting_requests"
    request_id = db.Column(db.String, primary_key=True)
    meeting_id = db.Column(db.String, db.ForeignKey("meetings.meeting_id", ondelete="CASCADE"), nullable=False)
    client_id = db.Column(db.String, db.ForeignKey("clients.client_id"), nullable=False)
    title = db.Column(db.String, nullable=False)
    detail = db.Column(db.Text)
    priority = db.Column(db.String)
    related_pages = db.Column(db.Text)
    related_kpis = db.Column(db.Text)
    status = db.Column(db.String)
    created_at = db.Column(db.String, nullable=False, default=_now_iso)
    updated_at = db.Column(db.String, nullable=False, default=_now_iso, onupdate=_now_iso)

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}


# ────────────────────────────────────────
# 施策
# ────────────────────────────────────────
class Action(db.Model):
    __tablename__ = "actions"
    action_id = db.Column(db.String, primary_key=True)
    client_id = db.Column(db.String, db.ForeignKey("clients.client_id"), nullable=False)
    action_date = db.Column(db.String, nullable=False)
    title = db.Column(db.String, nullable=False)
    detail = db.Column(db.Text)
    target_pages = db.Column(db.Text)
    purpose = db.Column(db.Text)
    expected_kpis = db.Column(db.Text)
    status = db.Column(db.String)
    memo = db.Column(db.Text)
    action_type = db.Column(db.String)
    implemented_date = db.Column(db.String)
    expected_effect_window_days = db.Column(db.Integer)
    target_queries = db.Column(db.Text)
    target_devices = db.Column(db.Text)
    before_note = db.Column(db.Text)
    after_note = db.Column(db.Text)
    created_at = db.Column(db.String, nullable=False, default=_now_iso)
    updated_at = db.Column(db.String, nullable=False, default=_now_iso, onupdate=_now_iso)

    request_links = db.relationship("ActionRequestLink", backref="action", lazy="select",
                                     cascade="all, delete-orphan")

    def to_dict(self):
        d = {c.name: getattr(self, c.name) for c in self.__table__.columns}
        d["related_request_ids"] = [link.request_id for link in self.request_links]
        return d


class ActionRequestLink(db.Model):
    __tablename__ = "action_request_links"
    __table_args__ = (db.UniqueConstraint("action_id", "request_id"),)
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    action_id = db.Column(db.String, db.ForeignKey("actions.action_id", ondelete="CASCADE"), nullable=False)
    request_id = db.Column(db.String, db.ForeignKey("meeting_requests.request_id", ondelete="CASCADE"), nullable=False)


# ────────────────────────────────────────
# AI出力キャッシュ
# ────────────────────────────────────────
class AiOutput(db.Model):
    __tablename__ = "ai_outputs"
    ai_output_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    client_id = db.Column(db.String, db.ForeignKey("clients.client_id"), nullable=False)
    year_month = db.Column(db.String, nullable=False)
    output_type = db.Column(db.String, nullable=False)
    summary_json = db.Column(db.Text, nullable=False)
    prompt_version = db.Column(db.String)
    source_data_hash = db.Column(db.String)
    created_at = db.Column(db.String, nullable=False, default=_now_iso)

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}


# ────────────────────────────────────────
# ページ診断
# ────────────────────────────────────────
class PageAudit(db.Model):
    __tablename__ = "page_audits"
    __table_args__ = (db.UniqueConstraint("client_id", "year_month", "url"),)
    audit_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    client_id = db.Column(db.String, db.ForeignKey("clients.client_id"), nullable=False)
    year_month = db.Column(db.String, nullable=False)
    url = db.Column(db.String, nullable=False)
    page_role = db.Column(db.String)
    audience = db.Column(db.String)
    main_offer = db.Column(db.String)
    cta_summary = db.Column(db.Text)
    content_summary = db.Column(db.Text)
    design_memo = db.Column(db.Text)
    screenshot_path_pc = db.Column(db.String)
    screenshot_path_sp = db.Column(db.String)
    visual_status = db.Column(db.String)
    visual_error = db.Column(db.Text)
    visual_signal_count = db.Column(db.Integer)
    checked_at = db.Column(db.String, nullable=False, default=_now_iso)

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}


# ────────────────────────────────────────
# Search Console
# ────────────────────────────────────────
class ScQueryReport(db.Model):
    __tablename__ = "sc_query_reports"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    client_id = db.Column(db.String, db.ForeignKey("clients.client_id"), nullable=False)
    year_month = db.Column(db.String, nullable=False)
    query = db.Column(db.String, nullable=False)
    clicks = db.Column(db.Float)
    impressions = db.Column(db.Float)
    ctr = db.Column(db.Float)
    position = db.Column(db.Float)
    created_at = db.Column(db.String, nullable=False, default=_now_iso)
    updated_at = db.Column(db.String, nullable=False, default=_now_iso, onupdate=_now_iso)

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns
                if c.name not in ("id",)}


class ScPageReport(db.Model):
    __tablename__ = "sc_page_reports"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    client_id = db.Column(db.String, db.ForeignKey("clients.client_id"), nullable=False)
    year_month = db.Column(db.String, nullable=False)
    page = db.Column(db.String, nullable=False)
    clicks = db.Column(db.Float)
    impressions = db.Column(db.Float)
    ctr = db.Column(db.Float)
    position = db.Column(db.Float)
    created_at = db.Column(db.String, nullable=False, default=_now_iso)
    updated_at = db.Column(db.String, nullable=False, default=_now_iso, onupdate=_now_iso)

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns
                if c.name not in ("id",)}


class ScImportLog(db.Model):
    __tablename__ = "sc_import_logs"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    client_id = db.Column(db.String, db.ForeignKey("clients.client_id"), nullable=False)
    year_month = db.Column(db.String, nullable=False)
    import_type = db.Column(db.String, nullable=False)
    source_csv_path = db.Column(db.String, nullable=False)
    row_count = db.Column(db.Integer, nullable=False)
    period_start = db.Column(db.String)
    period_end = db.Column(db.String)
    created_at = db.Column(db.String, nullable=False, default=_now_iso)

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns
                if c.name not in ("id",)}


# ────────────────────────────────────────
# ユーザー（Web認証用・新規追加）
# ────────────────────────────────────────
class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String, unique=True, nullable=False)
    password_hash = db.Column(db.String, nullable=False)
    display_name = db.Column(db.String)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.String, nullable=False, default=_now_iso)

    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return str(self.id)
