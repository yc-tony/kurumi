"""
通知層 — LINE Flex Message + Discord Embed 富文本推送
透過 .env 的 LINE_ENABLED / DISCORD_ENABLED 開關控制
"""
from __future__ import annotations

import logging
import os
from datetime import datetime

import requests

from src import config

logger = logging.getLogger(__name__)


# ── Discord Embed 格式化 ────────────────────────────────────────────────────

def _action_color(action: str) -> int:
    return config.DISCORD_COLOR.get(action, 0xAAAAAA)


def _build_discord_embeds_intraday(analysis: dict, now: str) -> list[dict]:
    mode = "intraday"
    embeds: list[dict] = []

    # Header embed
    embeds.append({
        "title": f"{config.MODE_ICON[mode]} 台股{config.MODE_LABEL[mode]}",
        "color": config.DISCORD_COLOR["intraday_header"],
        "fields": [
            {"name": "分析時間", "value": now, "inline": False},
            {
                "name": "【整體開盤評價】",
                "value": analysis.get("market_overview", "無"),
                "inline": False,
            },
        ],
        "footer": {"text": "Kurumi 台股 AI 推薦系統"},
    })

    for rec in analysis.get("recommendations", []):
        action = rec.get("action", "")
        emoji = config.ACTION_EMOJI.get(action, "⚪")
        fields = [
            {
                "name": "建議",
                "value": f"{emoji} **{action}** ｜ 信心：{rec.get('confidence', '-')}",
                "inline": False,
            },
            {
                "name": "掛單買點",
                "value": rec.get("buy_price") or "-",
                "inline": True,
            },
            {
                "name": "目標價",
                "value": rec.get("target_price") or "-",
                "inline": True,
            },
            {
                "name": "停損",
                "value": rec.get("stop_loss") or "-",
                "inline": True,
            },
        ]

        reasons = rec.get("reasons", [])
        if reasons:
            fields.append({
                "name": "分析理由",
                "value": "\n".join(f"• {r}" for r in reasons),
                "inline": False,
            })

        metrics = rec.get("key_metrics", {})
        if metrics:
            metric_lines = " ｜ ".join(f"{k}：{v}" for k, v in metrics.items())
            fields.append({"name": "關鍵數據", "value": metric_lines, "inline": False})

        embeds.append({
            "title": f"{emoji} {rec.get('stock_id')}",
            "color": _action_color(action),
            "description": f"**建議：{action}** ｜ 信心：{rec.get('confidence', '-')}",
            "fields": fields[1:],  # skip duplicate 建議 field
        })

    return embeds


def _build_discord_embeds_strategic(analysis: dict, now: str) -> list[dict]:
    mode = "strategic"
    embeds: list[dict] = []

    recs = analysis.get("recommendations", [])
    avoids = analysis.get("avoid_stocks", [])

    # Header embed
    embeds.append({
        "title": f"{config.MODE_ICON[mode]} 台股{config.MODE_LABEL[mode]}",
        "color": config.DISCORD_COLOR["strategic_header"],
        "fields": [
            {"name": "分析時間", "value": now, "inline": False},
            {
                "name": "【市場綜合評價】",
                "value": analysis.get("market_overview", "無"),
                "inline": False,
            },
            {"name": "推薦標的", "value": f"{len(recs)} 支", "inline": True},
            {"name": "應避免", "value": f"{len(avoids)} 支", "inline": True},
        ],
        "footer": {"text": "Kurumi 台股 AI 推薦系統"},
    })

    # Recommendation embeds
    for rec in recs:
        action = rec.get("action", "")
        emoji = config.ACTION_EMOJI.get(action, "⚪")
        fields = [
            {
                "name": "目標價",
                "value": rec.get("target_price") or "-",
                "inline": True,
            },
            {
                "name": "支撐位",
                "value": rec.get("support_price") or "-",
                "inline": True,
            },
            {
                "name": "停損",
                "value": rec.get("stop_loss") or "-",
                "inline": True,
            },
        ]

        if rec.get("technical_analysis"):
            fields.append({
                "name": "📐 技術面",
                "value": rec["technical_analysis"],
                "inline": False,
            })
        if rec.get("institutional_analysis"):
            fields.append({
                "name": "🏦 機構面",
                "value": rec["institutional_analysis"],
                "inline": False,
            })
        if rec.get("risk_note"):
            fields.append({
                "name": "⚠️ 風險提示",
                "value": rec["risk_note"],
                "inline": False,
            })

        metrics = rec.get("key_metrics", {})
        if metrics:
            metric_lines = "\n".join(
                f"**{k}**：{v['value']} — {v['note']}"
                if isinstance(v, dict) else f"**{k}**：{v}"
                for k, v in metrics.items()
            )
            fields.append({"name": "📊 關鍵指標", "value": metric_lines, "inline": False})

        embeds.append({
            "title": f"{emoji} {rec.get('stock_id')}",
            "color": _action_color(action),
            "description": f"**建議：{action}** ｜ 信心：{rec.get('confidence', '-')}",
            "fields": fields,
        })

    # Avoid embed
    if avoids:
        avoid_lines = "\n".join(
            f"❌ **{a.get('stock_id')}**：{'、'.join(a.get('reasons', []))}"
            for a in avoids
        )
        embeds.append({
            "title": "🚫 應避免的股票",
            "color": config.DISCORD_COLOR["avoid"],
            "description": avoid_lines,
        })

    return embeds


def _send_discord(analysis: dict) -> None:
    webhook_url = os.getenv("DISCORD_WEBHOOK_URL", "")
    if not webhook_url:
        raise ValueError("DISCORD_WEBHOOK_URL 未設定")

    mode = analysis.get("_mode", "strategic")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    if mode == "intraday":
        embeds = _build_discord_embeds_intraday(analysis, now)
    else:
        embeds = _build_discord_embeds_strategic(analysis, now)

    logger.info("Discord 推送 → mode=%s embeds=%d", mode, len(embeds))
    # Discord 限制單次最多 10 個 embeds，分批發送
    for i in range(0, len(embeds), 10):
        batch = embeds[i:i + 10]
        logger.info("Discord 推送 → 批次 %d/%d embeds=%d", i // 10 + 1, -(-len(embeds) // 10), len(batch))
        resp = requests.post(
            webhook_url,
            json={"embeds": batch},
            timeout=config.DISCORD_REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        logger.info("Discord 推送回應 → HTTP %d", resp.status_code)


# ── LINE Flex Message 格式化 ────────────────────────────────────────────────

def _action_line_color(action: str) -> str:
    return {"買進": "#00AA00", "觀望": "#FFAA00", "賣出": "#FF0000"}.get(action, "#888888")


def _build_line_bubble_header(analysis: dict, now: str) -> dict:
    mode = analysis.get("_mode", "strategic")
    recs = analysis.get("recommendations", [])
    avoids = analysis.get("avoid_stocks", [])
    icon = config.MODE_ICON[mode]
    label = config.MODE_LABEL[mode]
    header_color = "#0066FF" if mode == "intraday" else "#9B59B6"

    contents = [
        {"type": "text", "text": f"{icon} 台股{label}", "weight": "bold", "size": "lg", "color": header_color},
        {"type": "text", "text": now, "size": "sm", "color": "#999999"},
        {"type": "separator", "margin": "md"},
        {
            "type": "box", "layout": "vertical", "margin": "md", "spacing": "sm",
            "contents": [
                {"type": "text", "text": "【市場評價】" if mode == "strategic" else "【開盤評價】",
                 "weight": "bold", "size": "sm"},
                {"type": "text", "text": analysis.get("market_overview", "無"),
                 "size": "xs", "color": "#666666", "wrap": True},
            ],
        },
    ]

    if mode == "strategic":
        contents.append({
            "type": "box", "layout": "horizontal", "margin": "md", "spacing": "sm",
            "contents": [
                {
                    "type": "box", "layout": "vertical", "flex": 1,
                    "contents": [
                        {"type": "text", "text": "推薦標的", "size": "xs", "color": "#aaaaaa"},
                        {"type": "text", "text": f"{len(recs)} 支", "size": "xl",
                         "weight": "bold", "color": "#00AA00"},
                    ],
                },
                {"type": "separator"},
                {
                    "type": "box", "layout": "vertical", "flex": 1,
                    "contents": [
                        {"type": "text", "text": "應避免", "size": "xs", "color": "#aaaaaa"},
                        {"type": "text", "text": f"{len(avoids)} 支", "size": "xl",
                         "weight": "bold", "color": "#FF0000"},
                    ],
                },
            ],
        })

    return {
        "type": "bubble",
        "body": {"type": "box", "layout": "vertical", "spacing": "md", "contents": contents},
    }


def _build_line_bubble_intraday(rec: dict) -> dict:
    action = rec.get("action", "")
    emoji = config.ACTION_EMOJI.get(action, "⚪")
    color = _action_line_color(action)

    price_fields = [
        _line_row("掛單買點", rec.get("buy_price") or "-"),
        _line_row("目標價", rec.get("target_price") or "-"),
        _line_row("停損", rec.get("stop_loss") or "-"),
    ]

    reason_texts = [
        {"type": "text", "text": f"• {r}", "size": "xs", "color": "#00AA00", "wrap": True}
        for r in rec.get("reasons", [])
    ]

    metric_texts = []
    for k, v in rec.get("key_metrics", {}).items():
        metric_texts.append(
            {"type": "text", "text": f"{k}：{v}", "size": "xs", "color": "#555555", "wrap": True}
        )

    contents = [
        {
            "type": "box", "layout": "baseline", "spacing": "sm",
            "contents": [
                {"type": "text", "text": f"{emoji} {rec.get('stock_id')}", "weight": "bold",
                 "size": "lg", "flex": 2},
                {"type": "text", "text": action, "weight": "bold", "color": color,
                 "size": "sm", "flex": 1, "align": "end"},
            ],
        },
        {"type": "text", "text": f"信心：{rec.get('confidence', '-')}",
         "size": "xs", "color": "#aaaaaa", "margin": "xs"},
        {"type": "separator", "margin": "sm"},
        {"type": "box", "layout": "vertical", "margin": "sm", "spacing": "xs",
         "contents": price_fields},
    ]

    if reason_texts:
        contents += [{"type": "separator", "margin": "sm"},
                     {"type": "text", "text": "分析理由", "weight": "bold",
                      "size": "xs", "margin": "sm"},
                     *reason_texts]
    if metric_texts:
        contents += [{"type": "separator", "margin": "sm"},
                     {"type": "text", "text": "關鍵數據", "weight": "bold",
                      "size": "xs", "margin": "sm"},
                     *metric_texts]

    return {"type": "bubble",
            "body": {"type": "box", "layout": "vertical", "spacing": "sm", "contents": contents}}


def _build_line_bubble_strategic(rec: dict) -> dict:
    action = rec.get("action", "")
    emoji = config.ACTION_EMOJI.get(action, "⚪")
    color = _action_line_color(action)

    price_fields = [
        _line_row("目標價", rec.get("target_price") or "-"),
        _line_row("支撐位", rec.get("support_price") or "-"),
        _line_row("停損", rec.get("stop_loss") or "-"),
    ]

    contents = [
        {
            "type": "box", "layout": "baseline", "spacing": "sm",
            "contents": [
                {"type": "text", "text": f"{emoji} {rec.get('stock_id')}", "weight": "bold",
                 "size": "lg", "flex": 2},
                {"type": "text", "text": action, "weight": "bold", "color": color,
                 "size": "sm", "flex": 1, "align": "end"},
            ],
        },
        {"type": "text", "text": f"信心：{rec.get('confidence', '-')}",
         "size": "xs", "color": "#aaaaaa", "margin": "xs"},
        {"type": "separator", "margin": "sm"},
        {"type": "box", "layout": "vertical", "margin": "sm", "spacing": "xs",
         "contents": price_fields},
    ]

    for section_key, label, text_color in [
        ("technical_analysis", "📐 技術面", "#0066CC"),
        ("institutional_analysis", "🏦 機構面", "#006633"),
        ("risk_note", "⚠️ 風險", "#FF6600"),
    ]:
        if rec.get(section_key):
            contents += [
                {"type": "separator", "margin": "sm"},
                {"type": "text", "text": label, "weight": "bold", "size": "xs", "margin": "sm"},
                {"type": "text", "text": rec[section_key], "size": "xs",
                 "color": text_color, "wrap": True},
            ]

    metrics = rec.get("key_metrics", {})
    if metrics:
        metric_rows = []
        for k, v in metrics.items():
            val = v["value"] if isinstance(v, dict) else v
            note = v.get("note", "") if isinstance(v, dict) else ""
            metric_rows.append(
                {"type": "text", "text": f"• {k}：{val}　{note}",
                 "size": "xxs", "color": "#555555", "wrap": True}
            )
        contents += [
            {"type": "separator", "margin": "sm"},
            {"type": "text", "text": "📊 關鍵指標", "weight": "bold", "size": "xs", "margin": "sm"},
            *metric_rows,
        ]

    return {"type": "bubble",
            "body": {"type": "box", "layout": "vertical", "spacing": "sm", "contents": contents}}


def _build_line_bubble_avoid(avoids: list[dict]) -> dict:
    items = []
    for a in avoids:
        items.append({
            "type": "text",
            "text": f"❌ {a.get('stock_id')}：{'、'.join(a.get('reasons', []))}",
            "size": "xs", "color": "#FF0000", "wrap": True,
        })
    return {
        "type": "bubble",
        "body": {
            "type": "box", "layout": "vertical", "spacing": "sm",
            "contents": [
                {"type": "text", "text": "🚫 應避免的股票", "weight": "bold",
                 "size": "md", "color": "#FF0000"},
                {"type": "separator", "margin": "sm"},
                *items,
            ],
        },
    }


def _line_row(label: str, value: str) -> dict:
    return {
        "type": "box", "layout": "baseline", "spacing": "sm",
        "contents": [
            {"type": "text", "text": label, "color": "#aaaaaa", "size": "xs", "flex": 2},
            {"type": "text", "text": value, "weight": "bold", "size": "xs",
             "flex": 3, "wrap": True},
        ],
    }


def _send_line(analysis: dict) -> None:
    token = os.getenv("LINE_CHANNEL_ACCESS_TOKEN", "")
    user_id = os.getenv("LINE_USER_ID", "")
    if not token or not user_id:
        raise ValueError("LINE_CHANNEL_ACCESS_TOKEN 或 LINE_USER_ID 未設定")

    mode = analysis.get("_mode", "strategic")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    bubbles = [_build_line_bubble_header(analysis, now)]

    if mode == "intraday":
        for rec in analysis.get("recommendations", []):
            bubbles.append(_build_line_bubble_intraday(rec))
    else:
        for rec in analysis.get("recommendations", []):
            bubbles.append(_build_line_bubble_strategic(rec))
        avoids = analysis.get("avoid_stocks", [])
        if avoids:
            bubbles.append(_build_line_bubble_avoid(avoids))

    flex_message = {
        "type": "flex",
        "altText": f"台股{config.MODE_LABEL.get(mode, '分析')}報告",
        "contents": {"type": "carousel", "contents": bubbles},
    }

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {"to": user_id, "messages": [flex_message]}
    logger.info("LINE 推送 → mode=%s bubbles=%d", mode, len(bubbles))
    resp = requests.post(config.LINE_API_URL, headers=headers, json=payload,
                         timeout=config.LINE_REQUEST_TIMEOUT)
    resp.raise_for_status()
    logger.info("LINE 推送回應 → HTTP %d", resp.status_code)


# ── 公開 API ────────────────────────────────────────────────────────────────

def send_analysis(analysis: dict) -> dict[str, bool]:
    """
    將 AI 分析結果以 Embed / Flex Message 推送到已啟用的通知管道。
    回傳各管道的成功/失敗狀態。
    """
    results: dict[str, bool] = {}

    if os.getenv("LINE_ENABLED", "false").lower() == "true":
        try:
            _send_line(analysis)
            results["line"] = True
            logger.info("LINE 推送成功")
        except Exception as e:
            results["line"] = False
            logger.error("LINE 推送失敗：%s", e)

    if os.getenv("DISCORD_ENABLED", "false").lower() == "true":
        try:
            _send_discord(analysis)
            results["discord"] = True
            logger.info("Discord 推送成功")
        except Exception as e:
            results["discord"] = False
            logger.error("Discord 推送失敗：%s", e)

    if not results:
        logger.warning("LINE 與 Discord 均未啟用")

    return results
