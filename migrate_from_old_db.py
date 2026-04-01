"""
既存の app.db（旧SQLite）→ 新Webアプリ用DB への移行スクリプト

使い方:
  1. Thonny でこのファイルを開いて実行
  2. 旧DBパスを確認して Enter
  3. 移行完了のメッセージを確認
"""
import os
import sys
import sqlite3
from pathlib import Path

# run.py と同じ場所にいる前提
_here = Path(__file__).resolve().parent
os.chdir(_here)
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))


def migrate(old_db_path: str):
    print(f"\n[1/8] 旧DB接続: {old_db_path}")
    old_conn = sqlite3.connect(old_db_path)
    old_conn.row_factory = sqlite3.Row

    # 新DBはFlaskアプリ経由で初期化
    from app import create_app
    from app.models import (
        db, Client, MonthlyReport, MonthlyDevice, MonthlyChannel,
        MonthlyTopPage, Meeting, MeetingRequest, Action, ActionRequestLink,
        AiOutput, PageAudit, ScQueryReport, ScPageReport, ScImportLog,
    )

    app = create_app("development")

    with app.app_context():
        db.create_all()

        # ── clients ──────────────────────────────────────────
        print("[2/8] 顧客マスタを移行中...")
        rows = old_conn.execute("SELECT * FROM clients").fetchall()
        count = 0
        for r in rows:
            if Client.query.get(r["client_id"]):
                print(f"  SKIP（既存）: {r['client_id']} {r['client_name']}")
                continue
            c = Client(
                client_id=r["client_id"],
                client_name=r["client_name"],
                industry=_get(r, "industry"),
                site_type=_get(r, "site_type"),
                site_url=_get(r, "site_url"),
                business_summary=_get(r, "business_summary"),
                target_users=_get(r, "target_users"),
                main_kpis=_get(r, "main_kpis"),
                primary_kpi=_get(r, "primary_kpi"),
                cv_labels=_get(r, "cv_labels"),
                important_pages=_get(r, "important_pages"),
                preferred_tone=_get(r, "preferred_tone"),
                proposal_strength=_get(r, "proposal_strength"),
                focus_points=_get(r, "focus_points"),
                forbidden_phrases=_get(r, "forbidden_phrases"),
                preferred_phrases=_get(r, "preferred_phrases"),
                page_roles=_get(r, "page_roles"),
                seo_keywords=_get(r, "seo_keywords"),
                seo_support_keywords=_get(r, "seo_support_keywords"),
                competitor_urls=_get(r, "competitor_urls"),
                seo_focus_pages=_get(r, "seo_focus_pages"),
                created_at=r["created_at"],
                updated_at=r["updated_at"],
            )
            db.session.add(c)
            count += 1
            print(f"  追加: {r['client_id']} {r['client_name']}")
        db.session.commit()
        print(f"  → {count}件 完了")

        # ── monthly_reports ───────────────────────────────────
        print("[3/8] 月次レポートを移行中...")
        rows = old_conn.execute("SELECT * FROM monthly_reports").fetchall()
        old_id_to_new = {}
        count = 0
        for r in rows:
            existing = MonthlyReport.query.filter_by(
                client_id=r["client_id"], year_month=r["year_month"]).first()
            if existing:
                old_id_to_new[r["report_id"]] = existing.report_id
                continue
            rep = MonthlyReport(
                client_id=r["client_id"],
                year_month=r["year_month"],
                sessions=_get(r, "sessions"),
                pageviews=_get(r, "pageviews"),
                pages_per_session=_get(r, "pages_per_session"),
                avg_session_duration_sec=_get(r, "avg_session_duration_sec"),
                bounce_rate=_get(r, "bounce_rate"),
                cv_count=_get(r, "cv_count"),
                cv_rate=_get(r, "cv_rate"),
                source_pdf_path=_get(r, "source_pdf_path"),
                source_json_path=_get(r, "source_json_path"),
                data_hash=_get(r, "data_hash"),
                created_at=r["created_at"],
                updated_at=r["updated_at"],
            )
            db.session.add(rep)
            db.session.flush()
            old_id_to_new[r["report_id"]] = rep.report_id
            count += 1
        db.session.commit()
        print(f"  → {count}件 完了")

        # ── monthly_devices ───────────────────────────────────
        print("[4/8] デバイスデータを移行中...")
        rows = old_conn.execute("SELECT * FROM monthly_devices").fetchall()
        count = 0
        for r in rows:
            new_rid = old_id_to_new.get(r["report_id"])
            if new_rid is None:
                continue
            if MonthlyDevice.query.filter_by(
                    report_id=new_rid, device_type=r["device_type"]).first():
                continue
            db.session.add(MonthlyDevice(
                report_id=new_rid,
                device_type=r["device_type"],
                share_percent=_get(r, "share_percent"),
            ))
            count += 1
        db.session.commit()
        print(f"  → {count}件 完了")

        # ── monthly_channels ──────────────────────────────────
        print("[4/8] チャンネルデータを移行中...")
        rows = old_conn.execute("SELECT * FROM monthly_channels").fetchall()
        count = 0
        for r in rows:
            new_rid = old_id_to_new.get(r["report_id"])
            if new_rid is None:
                continue
            if MonthlyChannel.query.filter_by(
                    report_id=new_rid, channel_name=r["channel_name"]).first():
                continue
            db.session.add(MonthlyChannel(
                report_id=new_rid,
                channel_name=r["channel_name"],
                share_percent=_get(r, "share_percent"),
            ))
            count += 1
        db.session.commit()
        print(f"  → {count}件 完了")

        # ── monthly_top_pages ─────────────────────────────────
        rows = old_conn.execute("SELECT * FROM monthly_top_pages").fetchall()
        count = 0
        for r in rows:
            new_rid = old_id_to_new.get(r["report_id"])
            if new_rid is None:
                continue
            db.session.add(MonthlyTopPage(
                report_id=new_rid,
                page_type=_get(r, "page_type"),
                page_title=_get(r, "page_title"),
                page_path=_get(r, "page_path"),
                metric_name=_get(r, "metric_name"),
                metric_value=_get(r, "metric_value"),
            ))
            count += 1
        db.session.commit()
        print(f"  上位ページ: {count}件 完了")

        # ── meetings ──────────────────────────────────────────
        print("[5/8] 打ち合わせを移行中...")
        rows = old_conn.execute("SELECT * FROM meetings").fetchall()
        count = 0
        for r in rows:
            if Meeting.query.get(r["meeting_id"]):
                continue
            db.session.add(Meeting(
                meeting_id=r["meeting_id"],
                client_id=r["client_id"],
                meeting_date=r["meeting_date"],
                summary=_get(r, "summary"),
                notes=_get(r, "notes"),
                hypothesis=_get(r, "hypothesis"),
                decision_summary=_get(r, "decision_summary"),
                next_check_point=_get(r, "next_check_point"),
                priority_theme=_get(r, "priority_theme"),
                created_at=r["created_at"],
                updated_at=r["updated_at"],
            ))
            count += 1
        db.session.commit()
        print(f"  → {count}件 完了")

        # ── meeting_requests ──────────────────────────────────
        rows = old_conn.execute("SELECT * FROM meeting_requests").fetchall()
        count = 0
        for r in rows:
            if MeetingRequest.query.get(r["request_id"]):
                continue
            db.session.add(MeetingRequest(
                request_id=r["request_id"],
                meeting_id=r["meeting_id"],
                client_id=r["client_id"],
                title=r["title"],
                detail=_get(r, "detail"),
                priority=_get(r, "priority"),
                related_pages=_get(r, "related_pages"),
                related_kpis=_get(r, "related_kpis"),
                status=_get(r, "status"),
                created_at=r["created_at"],
                updated_at=r["updated_at"],
            ))
            count += 1
        db.session.commit()
        print(f"  要望: {count}件 完了")

        # ── actions ───────────────────────────────────────────
        print("[6/8] 施策を移行中...")
        rows = old_conn.execute("SELECT * FROM actions").fetchall()
        count = 0
        for r in rows:
            if Action.query.get(r["action_id"]):
                continue
            db.session.add(Action(
                action_id=r["action_id"],
                client_id=r["client_id"],
                action_date=r["action_date"],
                title=r["title"],
                detail=_get(r, "detail"),
                target_pages=_get(r, "target_pages"),
                purpose=_get(r, "purpose"),
                expected_kpis=_get(r, "expected_kpis"),
                status=_get(r, "status"),
                memo=_get(r, "memo"),
                action_type=_get(r, "action_type"),
                implemented_date=_get(r, "implemented_date"),
                expected_effect_window_days=_get(r, "expected_effect_window_days"),
                target_queries=_get(r, "target_queries"),
                target_devices=_get(r, "target_devices"),
                before_note=_get(r, "before_note"),
                after_note=_get(r, "after_note"),
                created_at=r["created_at"],
                updated_at=r["updated_at"],
            ))
            count += 1
        db.session.commit()
        print(f"  → {count}件 完了")

        # ── action_request_links ──────────────────────────────
        rows = old_conn.execute("SELECT * FROM action_request_links").fetchall()
        count = 0
        for r in rows:
            existing = ActionRequestLink.query.filter_by(
                action_id=r["action_id"], request_id=r["request_id"]).first()
            if existing:
                continue
            db.session.add(ActionRequestLink(
                action_id=r["action_id"],
                request_id=r["request_id"],
            ))
            count += 1
        db.session.commit()
        print(f"  施策↔要望リンク: {count}件 完了")

        # ── ai_outputs ────────────────────────────────────────
        print("[7/8] AI出力を移行中...")
        rows = old_conn.execute("SELECT * FROM ai_outputs").fetchall()
        count = 0
        for r in rows:
            db.session.add(AiOutput(
                client_id=r["client_id"],
                year_month=r["year_month"],
                output_type=_get(r, "output_type") or "monthly_summary",
                summary_json=r["summary_json"],
                prompt_version=_get(r, "prompt_version"),
                source_data_hash=_get(r, "source_data_hash"),
                created_at=r["created_at"],
            ))
            count += 1
        db.session.commit()
        print(f"  → {count}件 完了")

        # ── Search Console ────────────────────────────────────
        print("[8/8] Search Consoleデータを移行中...")
        for tbl_name, Model, key_col in [
            ("sc_query_reports",  ScQueryReport,  "query"),
            ("sc_page_reports",   ScPageReport,   "page"),
        ]:
            try:
                rows = old_conn.execute(f"SELECT * FROM {tbl_name}").fetchall()
            except sqlite3.OperationalError:
                print(f"  {tbl_name}: テーブルなし（スキップ）")
                continue
            count = 0
            for r in rows:
                obj = Model(
                    client_id=r["client_id"],
                    year_month=r["year_month"],
                    clicks=_get(r, "clicks"),
                    impressions=_get(r, "impressions"),
                    ctr=_get(r, "ctr"),
                    position=_get(r, "position"),
                    created_at=r["created_at"],
                    updated_at=r["updated_at"],
                )
                setattr(obj, key_col, r[key_col])
                db.session.add(obj)
                count += 1
            db.session.commit()
            print(f"  {tbl_name}: {count}件 完了")

        # ── 完了サマリー ──────────────────────────────────────
        print("\n" + "=" * 50)
        print("  移行完了！")
        print(f"  顧客数     : {Client.query.count()}")
        print(f"  月次レポート: {MonthlyReport.query.count()}")
        print(f"  打ち合わせ : {Meeting.query.count()}")
        print(f"  施策       : {Action.query.count()}")
        print("=" * 50)
        print("\nブラウザで http://127.0.0.1:5050 を開いて確認してください。")

    old_conn.close()


def _get(row, key):
    """カラムが存在しない場合は None を返す"""
    try:
        return row[key]
    except (IndexError, KeyError):
        return None


if __name__ == "__main__":
    import subprocess

    new_db = (_here / "data" / "app.db").resolve()

    print("旧DBファイル（app.db）をシステム内で検索中...")
    found_list = []
    try:
        result = subprocess.run(
            ["find", str(Path.home()), "-name", "app.db", "-not", "-path", "*/Trash/*"],
            capture_output=True, text=True, timeout=15
        )
        for line in result.stdout.strip().splitlines():
            p = Path(line.strip()).resolve()
            if p != new_db and p.exists():
                found_list.append(p)
    except Exception:
        pass

    found = None
    if len(found_list) == 1:
        found = found_list[0]
        print(f"\n旧DBを検出: {found}")
        ans = input("このDBを使いますか？ [Enter=はい / 別のパスを入力=変更]: ").strip()
        if ans:
            found = Path(ans.strip("'\"")).expanduser().resolve()
    elif len(found_list) > 1:
        print("\n複数のDBが見つかりました。番号を選択してください:")
        for i, p in enumerate(found_list):
            print(f"  [{i+1}] {p}")
        print(f"  [0] 手動でパスを入力")
        sel = input("番号: ").strip()
        try:
            idx = int(sel)
            if idx == 0:
                found = None
            else:
                found = found_list[idx - 1]
        except ValueError:
            found = None
    else:
        print("自動検出できませんでした。")

    if not found:
        print("\n旧DBのフルパスを入力してください")
        print("例: /Users/igarashi/Documents/Claude/Projects/PDCAメーカー/v2/data/app.db")
        path_input = input("> ").strip().strip("'\"")
        # フォルダが渡された場合は app.db を補完
        p = Path(path_input).expanduser().resolve()
        if p.is_dir():
            p = p / "data" / "app.db"
        found = p

    if not found.exists():
        print(f"\nエラー: ファイルが見つかりません: {found}")
        sys.exit(1)

    if found == new_db:
        print("エラー: 新しいWebアプリのDBが指定されています。旧DBのパスを指定してください。")
        sys.exit(1)

    print(f"\n移行元: {found}")
    print(f"移行先: {new_db}")
    migrate(str(found))
