"""PDF 抽出サービス — 既存の GA4PdfExtractor を Web 向けに簡略移植

既存の完全版を移植する場合は、元ファイルの GA4PdfExtractor クラス（1771-2646行）を
このファイルにコピーし、パス関連のみ修正してください。
ここでは Web API から呼べる最小限のインターフェースを提供します。
"""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


def extract_ga4_pdf(
    pdf_path: str,
    client_id: str,
    year_month: Optional[str] = None,
) -> Dict[str, Any]:
    """GA4 レポート PDF からデータを抽出して辞書で返す"""
    try:
        import pdfplumber
    except ImportError:
        raise RuntimeError("pdfplumber がインストールされていません: pip install pdfplumber")

    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF が見つかりません: {pdf_path}")

    body_text = ""
    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                body_text += text + "\n"

    # テキスト正規化
    body_text = _normalize_text(body_text)

    # 年月推定
    if not year_month:
        year_month = _extract_year_month(body_text)

    # メトリクス抽出
    metrics = _extract_metrics(body_text)

    # デバイス比率
    device_share = _extract_device_share(body_text)

    # チャンネル比率
    channel_share = _extract_channel_share(body_text)

    # 上位ページ
    top_pages = _extract_top_pages(body_text)

    result = {
        "schema_version": "2.4",
        "client_id": client_id,
        "year_month": year_month,
        "source_pdf": str(pdf_path),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "metrics": metrics,
        "device_share": device_share,
        "channel_share": channel_share,
        "top_pages": top_pages,
        "extraction_meta": {
            "text_length": len(body_text),
            "extractor": "web_simplified",
        },
    }
    return result


def _normalize_text(text: str) -> str:
    """テキスト正規化"""
    text = text.replace("\u3000", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _extract_year_month(text: str) -> str:
    """PDF テキストから年月を推定"""
    patterns = [
        r"(\d{4})年(\d{1,2})月",
        r"(\d{4})/(\d{1,2})",
        r"(\d{4})-(\d{1,2})",
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            y, mo = int(m.group(1)), int(m.group(2))
            if 2020 <= y <= 2030 and 1 <= mo <= 12:
                return f"{y}-{mo:02d}"
    # フォールバック: 現在月の前月
    now = datetime.now()
    if now.month == 1:
        return f"{now.year - 1}-12"
    return f"{now.year}-{now.month - 1:02d}"


def _safe_int(val: str) -> Optional[int]:
    try:
        return int(re.sub(r"[,\s]", "", val))
    except (ValueError, TypeError):
        return None


def _safe_float(val: str) -> Optional[float]:
    try:
        return float(re.sub(r"[,\s%]", "", val))
    except (ValueError, TypeError):
        return None


def _extract_metrics(text: str) -> Dict[str, Any]:
    """主要メトリクスを抽出"""
    metrics: Dict[str, Any] = {}

    # セッション
    m = re.search(r"(?:セッション|sessions?)\s*[:：]?\s*([\d,]+)", text, re.IGNORECASE)
    if m:
        metrics["sessions"] = _safe_int(m.group(1))

    # PV
    m = re.search(r"(?:表示回数|ページビュー|pageviews?|PV)\s*[:：]?\s*([\d,]+)", text, re.IGNORECASE)
    if m:
        metrics["pageviews"] = _safe_int(m.group(1))

    # ページ/セッション
    m = re.search(r"(?:ページ/セッション|pages?.per.session)\s*[:：]?\s*([\d.,]+)", text, re.IGNORECASE)
    if m:
        metrics["pages_per_session"] = _safe_float(m.group(1))

    # 平均セッション時間
    m = re.search(r"(?:平均.*?(?:セッション|エンゲージメント).*?時間|avg.*?session.*?duration)\s*[:：]?\s*(\d+)\s*(?:分|m)", text, re.IGNORECASE)
    if m:
        metrics["avg_session_duration_sec"] = int(m.group(1)) * 60
    else:
        m = re.search(r"(?:平均.*?時間|avg.*?duration)\s*[:：]?\s*(\d+)\s*(?:秒|s)", text, re.IGNORECASE)
        if m:
            metrics["avg_session_duration_sec"] = _safe_int(m.group(1))

    # 直帰率
    m = re.search(r"(?:直帰率|bounce.rate)\s*[:：]?\s*([\d.,]+)\s*%?", text, re.IGNORECASE)
    if m:
        metrics["bounce_rate"] = _safe_float(m.group(1))

    # CV数
    m = re.search(r"(?:コンバージョン|CV|お問い合わせ完了|conversions?)\s*[:：]?\s*([\d,]+)", text, re.IGNORECASE)
    if m:
        metrics["cv_count"] = _safe_int(m.group(1))

    # CV率
    m = re.search(r"(?:CV率|コンバージョン率|conversion.rate)\s*[:：]?\s*([\d.,]+)\s*%?", text, re.IGNORECASE)
    if m:
        metrics["cv_rate"] = _safe_float(m.group(1))

    return metrics


def _extract_device_share(text: str) -> Dict[str, float]:
    """デバイス比率を抽出"""
    share = {}
    for device, keywords in [
        ("desktop", ["desktop", "デスクトップ", "PC"]),
        ("mobile", ["mobile", "モバイル", "スマートフォン"]),
        ("tablet", ["tablet", "タブレット"]),
    ]:
        for kw in keywords:
            m = re.search(rf"{kw}\s*[:：]?\s*([\d.,]+)\s*%", text, re.IGNORECASE)
            if m:
                share[device] = _safe_float(m.group(1))
                break
    return share


def _extract_channel_share(text: str) -> Dict[str, float]:
    """チャンネル比率を抽出"""
    share = {}
    for channel, keywords in [
        ("Organic Search", ["organic.search", "自然検索", "オーガニック"]),
        ("Direct", ["direct", "ダイレクト", "直接"]),
        ("Referral", ["referral", "リファラル", "参照元"]),
        ("Social", ["social", "ソーシャル", "SNS"]),
    ]:
        for kw in keywords:
            m = re.search(rf"{kw}\s*[:：]?\s*([\d.,]+)\s*%", text, re.IGNORECASE)
            if m:
                share[channel] = _safe_float(m.group(1))
                break
    return share


def _extract_top_pages(text: str) -> List[Dict[str, Any]]:
    """上位ページ情報を抽出（簡易版）"""
    pages = []
    # "ページ名 数値" のパターンを探す
    for m in re.finditer(r"(/[^\s]{3,50})\s+([\d,]+)", text):
        path = m.group(1)
        val = _safe_int(m.group(2))
        if val and val > 0:
            pages.append({
                "page_type": "page",
                "page_title": "",
                "page_path": path,
                "metric_name": "pageviews",
                "metric_value": val,
            })
    return pages[:10]
