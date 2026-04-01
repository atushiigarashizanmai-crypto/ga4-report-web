"""レポート生成サービス — SummaryGenerator + Markdown レポート生成

既存の完全版を移植する場合は、元ファイルの以下を統合してください:
- SummaryGenerator クラス (2650-2922行)
- build_markdown_report 関数 (6482行付近)
- build_seo_diagnostics 関数 (3925行付近)
"""
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from flask import current_app
from ..models import (db, Client, MonthlyReport, Meeting, MeetingRequest,
                      Action, ScQueryReport, ScPageReport, AiOutput)


def generate_monthly_report(
    client_id: str,
    year_month: str,
    use_openai: bool = True,
) -> Dict[str, Any]:
    """月次レポートを生成し、ファイル保存＆結果を返す"""
    client = Client.query.get(client_id)
    if not client:
        raise ValueError(f"顧客が見つかりません: {client_id}")

    report = MonthlyReport.query.filter_by(
        client_id=client_id, year_month=year_month).first()
    if not report:
        raise ValueError(f"月次データがありません: {year_month}")

    # 前月データ
    prev_ym = _prev_year_month(year_month)
    prev_report = MonthlyReport.query.filter_by(
        client_id=client_id, year_month=prev_ym).first()

    # 最近の打ち合わせ要望
    recent_requests = _get_recent_requests(client_id)

    # 最近の施策
    recent_actions = _get_recent_actions(client_id)

    # SC データ
    sc_queries = ScQueryReport.query.filter_by(
        client_id=client_id, year_month=year_month)\
        .order_by(ScQueryReport.clicks.desc()).limit(20).all()

    # AI要約生成
    current_data = report.to_dict()
    previous_data = prev_report.to_dict() if prev_report else None

    summary = _generate_summary(
        client, current_data, previous_data,
        recent_requests, recent_actions, sc_queries,
        use_openai=use_openai,
    )

    # Markdown レポート生成
    markdown = _build_markdown_report(
        client, current_data, previous_data,
        recent_requests, recent_actions, summary, sc_queries,
    )

    # ファイル保存
    data_dir = Path(current_app.config["DATA_FOLDER"]) / client_id / "reports"
    data_dir.mkdir(parents=True, exist_ok=True)
    md_path = data_dir / f"{year_month}_report.md"
    md_path.write_text(markdown, encoding="utf-8")

    # AI 出力をDBに保存
    ai_output = AiOutput(
        client_id=client_id,
        year_month=year_month,
        output_type="monthly_summary",
        summary_json=json.dumps(summary, ensure_ascii=False),
        prompt_version="web_v1",
    )
    db.session.add(ai_output)
    db.session.commit()

    return {
        "markdown": markdown,
        "summary": summary,
        "generation_mode": summary.get("_meta", {}).get("generation_mode", "unknown"),
    }


def _prev_year_month(ym: str) -> str:
    y, m = int(ym[:4]), int(ym[5:7])
    if m == 1:
        return f"{y-1}-12"
    return f"{y}-{m-1:02d}"


def _get_recent_requests(client_id: str, lookback_days: int = 180) -> List[Dict]:
    cutoff = (date.today() - timedelta(days=lookback_days)).isoformat()
    meetings = Meeting.query.filter(
        Meeting.client_id == client_id,
        Meeting.meeting_date >= cutoff
    ).all()
    requests = []
    for m in meetings:
        for r in m.requests:
            requests.append(r.to_dict())
    return requests


def _get_recent_actions(client_id: str, lookback_days: int = 90) -> List[Dict]:
    cutoff = (date.today() - timedelta(days=lookback_days)).isoformat()
    actions = Action.query.filter(
        Action.client_id == client_id,
        Action.action_date >= cutoff
    ).all()
    return [a.to_dict() for a in actions]


def _generate_summary(
    client: Client,
    current_data: Dict,
    previous_data: Optional[Dict],
    recent_requests: List[Dict],
    recent_actions: List[Dict],
    sc_queries: list,
    use_openai: bool = True,
) -> Dict[str, Any]:
    """AI 要約を生成（OpenAI or ルールベース）"""

    api_key = current_app.config.get("OPENAI_API_KEY")

    if use_openai and api_key:
        try:
            result = _generate_with_openai(
                client, current_data, previous_data,
                recent_requests, recent_actions, sc_queries, api_key)
            if result:
                result.setdefault("_meta", {})["generation_mode"] = "openai"
                return result
        except Exception as e:
            print(f"[WARN] OpenAI生成失敗、ルールベースにフォールバック: {e}")

    # ルールベースフォールバック
    result = _generate_rule_based(
        client, current_data, previous_data, recent_requests, recent_actions)
    result.setdefault("_meta", {})["generation_mode"] = "rule_based"
    return result


def _generate_with_openai(
    client, current_data, previous_data,
    recent_requests, recent_actions, sc_queries, api_key,
) -> Optional[Dict]:
    """OpenAI API でレポート要約を生成"""
    try:
        from openai import OpenAI
    except ImportError:
        return None

    oc = OpenAI(api_key=api_key)

    # ペイロード構築
    payload = {
        "client_name": client.client_name,
        "industry": client.industry or "",
        "site_type": client.site_type or "",
        "year_month": current_data.get("year_month", ""),
        "current_metrics": {
            k: current_data.get(k) for k in [
                "sessions", "pageviews", "pages_per_session",
                "avg_session_duration_sec", "bounce_rate", "cv_count", "cv_rate"
            ]
        },
    }
    if previous_data:
        payload["previous_metrics"] = {
            k: previous_data.get(k) for k in [
                "sessions", "pageviews", "pages_per_session",
                "avg_session_duration_sec", "bounce_rate", "cv_count", "cv_rate"
            ]
        }

    if recent_requests:
        payload["recent_requests"] = [
            {"title": r.get("title", ""), "priority": r.get("priority", "")}
            for r in recent_requests[:5]
        ]
    if recent_actions:
        payload["recent_actions"] = [
            {"title": a.get("title", ""), "status": a.get("status", "")}
            for a in recent_actions[:5]
        ]
    if sc_queries:
        payload["top_queries"] = [
            {"query": q.query, "clicks": q.clicks, "position": q.position}
            for q in sc_queries[:10]
        ]

    system_prompt = (
        "あなたはWebマーケティングのプロフェッショナルです。"
        "GA4アクセス解析データに基づき、お客様向けの月次レポート要約を作成してください。"
        "日本語で、やさしく分かりやすい言葉で書いてください。"
        "結果はJSON形式で返してください。"
    )
    user_prompt = (
        f"以下のデータを元に月次レポート要約を生成してください:\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}\n\n"
        f"以下のJSON形式で返してください:\n"
        f'{{"summary": ["要約1", "要約2"], "changes": ["変化1"], '
        f'"insights": ["気づき1"], "next_actions": ["提案1"]}}'
    )

    models = current_app.config.get("OPENAI_MODELS", ["gpt-5.4", "gpt-5-mini", "gpt-4.1-mini"])
    for model in models:
        try:
            resp = oc.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=1400,
                temperature=0.4,
            )
            text = resp.choices[0].message.content.strip()
            # JSON抽出
            if "```" in text:
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
                text = text.strip()
            parsed = json.loads(text)
            parsed.setdefault("_meta", {})["used_model"] = model
            return parsed
        except Exception:
            continue
    return None


def _generate_rule_based(
    client, current_data, previous_data,
    recent_requests, recent_actions,
) -> Dict[str, Any]:
    """ルールベースのレポート要約生成"""
    summary = []
    changes = []
    insights = []
    next_actions = []

    sessions = current_data.get("sessions")
    cv_count = current_data.get("cv_count")

    if sessions:
        summary.append(f"今月のセッション数は {sessions:,} でした。")
    if cv_count is not None:
        summary.append(f"コンバージョン数は {cv_count} 件です。")

    if previous_data:
        prev_sessions = previous_data.get("sessions")
        if sessions and prev_sessions:
            diff = sessions - prev_sessions
            pct = (diff / prev_sessions * 100) if prev_sessions else 0
            direction = "増加" if diff > 0 else "減少"
            changes.append(f"セッション数は前月比 {abs(diff):,} ({abs(pct):.1f}%) {direction}しました。")

        prev_cv = previous_data.get("cv_count")
        if cv_count is not None and prev_cv is not None:
            diff = cv_count - prev_cv
            direction = "増加" if diff > 0 else "減少"
            changes.append(f"CV数は前月比 {abs(diff)} 件{direction}しました。")

    if recent_requests:
        insights.append("お客様からの要望に対応中の項目があります。")
    if recent_actions:
        done = sum(1 for a in recent_actions if a.get("status") == "完了")
        insights.append(f"最近の施策 {len(recent_actions)} 件中 {done} 件が完了しています。")

    next_actions.append("引き続きアクセス状況をモニタリングしていきます。")

    return {
        "summary": summary or ["月次データを確認してください。"],
        "changes": changes or ["前月データがないため比較できません。"],
        "insights": insights or ["特記事項なし"],
        "next_actions": next_actions,
    }


def _build_markdown_report(
    client, current_data, previous_data,
    recent_requests, recent_actions, summary, sc_queries,
) -> str:
    """Markdown 形式のレポートを生成"""
    lines = []
    ym = current_data.get("year_month", "")
    lines.append(f"# {client.client_name} 様 月次アクセス解析レポート")
    lines.append(f"**対象期間:** {ym}")
    lines.append("")

    # 要約
    lines.append("## サマリー")
    for s in summary.get("summary", []):
        lines.append(f"- {s}")
    lines.append("")

    # 主要指標
    lines.append("## 主要指標")
    lines.append("")
    lines.append("| 指標 | 今月 | 前月 | 増減 |")
    lines.append("|------|------|------|------|")

    metric_labels = [
        ("sessions", "セッション"),
        ("pageviews", "PV"),
        ("cv_count", "CV数"),
        ("cv_rate", "CV率"),
        ("bounce_rate", "直帰率"),
        ("pages_per_session", "PV/セッション"),
    ]
    for key, label in metric_labels:
        curr = current_data.get(key)
        prev = previous_data.get(key) if previous_data else None
        curr_str = f"{curr:,}" if isinstance(curr, int) else (f"{curr}" if curr is not None else "-")
        prev_str = f"{prev:,}" if isinstance(prev, int) else (f"{prev}" if prev is not None else "-")
        if curr is not None and prev is not None:
            diff = curr - prev
            diff_str = f"+{diff:,}" if diff > 0 else f"{diff:,}" if isinstance(diff, int) else (f"+{diff:.1f}" if diff > 0 else f"{diff:.1f}")
        else:
            diff_str = "-"
        lines.append(f"| {label} | {curr_str} | {prev_str} | {diff_str} |")
    lines.append("")

    # 変化
    if summary.get("changes"):
        lines.append("## 前月からの変化")
        for c in summary["changes"]:
            lines.append(f"- {c}")
        lines.append("")

    # インサイト
    if summary.get("insights"):
        lines.append("## 分析と気づき")
        for i in summary["insights"]:
            lines.append(f"- {i}")
        lines.append("")

    # 上位ページ
    top_pages = current_data.get("top_pages", [])
    if top_pages:
        lines.append("## アクセス上位ページ")
        lines.append("")
        lines.append("| ページ | 指標 | 値 |")
        lines.append("|--------|------|-----|")
        for p in top_pages[:10]:
            title = p.get("page_title") or p.get("page_path", "")
            lines.append(f"| {title} | {p.get('metric_name', '')} | {p.get('metric_value', '')} |")
        lines.append("")

    # SC データ
    if sc_queries:
        lines.append("## Search Console 上位クエリ")
        lines.append("")
        lines.append("| クエリ | クリック | 表示回数 | 順位 |")
        lines.append("|--------|---------|---------|------|")
        for q in sc_queries[:10]:
            lines.append(f"| {q.query} | {q.clicks or 0:.0f} | {q.impressions or 0:.0f} | {q.position or 0:.1f} |")
        lines.append("")

    # 次のアクション
    if summary.get("next_actions"):
        lines.append("## 今後のご提案")
        for a in summary["next_actions"]:
            lines.append(f"- {a}")
        lines.append("")

    lines.append("---")
    lines.append(f"*レポート生成: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC*")

    return "\n".join(lines)
