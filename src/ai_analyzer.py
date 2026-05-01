"""
AI 分析層 — 支援多 provider，統一透過 OpenAI SDK 介面

流程：逐支股票個別分析 → 彙整篩選 Top N

Provider 設定由 .env 的 AI_PROVIDER 控制：
  openai  → OpenAI API
  gemini  → Google Gemini (OpenAI-compatible endpoint)
  claude  → Anthropic Claude (OpenAI-compatible endpoint)
  mlx     → 本機 MLX server (OpenAI-compatible)
"""
from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass

from openai import OpenAI

from src import config

logger = logging.getLogger(__name__)


# ── Provider 設定 ──────────────────────────────────────────────────────────

@dataclass
class ProviderConfig:
    base_url: str | None
    api_key: str
    model: str


def _build_provider_config() -> ProviderConfig:
    provider = os.getenv("AI_PROVIDER", "openai").lower()

    if provider not in config.AI_PROVIDER_CONFIG:
        raise ValueError(f"Unknown AI_PROVIDER: {provider}")

    prov_cfg = config.AI_PROVIDER_CONFIG[provider]

    base_url = prov_cfg["base_url"]
    model = prov_cfg["default_model"]

    env_base_url = os.getenv("AI_BASE_URL", "").strip()
    env_model = os.getenv("AI_MODEL", "").strip()

    if env_base_url:
        base_url = env_base_url
    if env_model:
        model = env_model

    api_key_map = {
        "openai": os.getenv("OPENAI_API_KEY", ""),
        "gemini": os.getenv("GEMINI_API_KEY", ""),
        "claude": os.getenv("ANTHROPIC_API_KEY", ""),
        "mlx": "mlx",
    }
    api_key = api_key_map.get(provider, "")

    return ProviderConfig(
        base_url=base_url,
        api_key=api_key,
        model=model,
    )


def _get_client() -> tuple[OpenAI, ProviderConfig]:
    cfg = _build_provider_config()
    kwargs = {"api_key": cfg.api_key}
    if cfg.base_url:
        kwargs["base_url"] = cfg.base_url
    return OpenAI(**kwargs), cfg


# ── 資料壓縮 ──────────────────────────────────────────────────────────────

_DROP_FIELDS = {"stock_id", "Trading_money", "Trading_turnover", "spread"}


def _compact_stock_data(stock: dict) -> dict:
    """移除冗餘欄位，壓縮單支股票資料。"""
    cleaned = {"stock_id": stock.get("stock_id")}
    for key, rows in stock.items():
        if key == "stock_id":
            continue
        if isinstance(rows, list):
            cleaned[key] = [
                {k: v for k, v in r.items() if k not in _DROP_FIELDS}
                for r in rows
            ]
        else:
            cleaned[key] = rows
    return cleaned


# ── AI 呼叫 ───────────────────────────────────────────────────────────────

def _chat(client: OpenAI, cfg: ProviderConfig, provider: str,
          system_prompt: str, user_message: str) -> str:
    extra = {} if provider == "mlx" else {"response_format": {"type": "json_object"}}

    logger.info("AI 請求 → provider=%s model=%s", provider, cfg.model)
    logger.info("AI system_prompt →\n%s", system_prompt)
    logger.info("AI user_message →\n%s", user_message)

    response = client.chat.completions.create(
        model=cfg.model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        temperature=config.AI_TEMPERATURE,
        **extra,
    )

    raw = response.choices[0].message.content or "{}"
    logger.info("AI 回應 → 長度=%d 字元\n%s", len(raw), raw)
    return raw


def _parse_json(raw: str) -> dict:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"parse_error": True, "raw": raw}


# ── 單支股票分析 ──────────────────────────────────────────────────────────

def _analyze_single_stock(client: OpenAI, cfg: ProviderConfig, provider: str,
                          stock_data: dict, mode: str) -> dict:
    system_prompt = (
        config.SINGLE_INTRADAY_SYSTEM_PROMPT
        if mode == "intraday"
        else config.SINGLE_STRATEGIC_SYSTEM_PROMPT
    )

    compact = _compact_stock_data(stock_data)
    sid = compact["stock_id"]
    user_message = (
        f"請分析股票 {sid} 的數據：\n"
        f"{json.dumps(compact, ensure_ascii=False, separators=(',', ':'))}"
    )

    logger.info("開始分析個股 %s ...", sid)
    raw = _chat(client, cfg, provider, system_prompt, user_message)
    result = _parse_json(raw)

    if "stock_id" not in result:
        result["stock_id"] = sid

    return result


# ── 彙整篩選 ──────────────────────────────────────────────────────────────

def _select_top_stocks(client: OpenAI, cfg: ProviderConfig, provider: str,
                       analyses: list[dict], top_n: int) -> dict:
    user_message = (
        f"以下是 {len(analyses)} 支股票的個別分析結果，"
        f"請挑選最多 {top_n} 支最值得投資的股票，並列出應避免的風險股。\n\n"
        f"個股分析：\n{json.dumps(analyses, ensure_ascii=False, separators=(',', ':'))}"
    )

    logger.info("彙整篩選 → %d 支個股分析，選出 Top %d ...", len(analyses), top_n)
    raw = _chat(client, cfg, provider, config.SELECTION_SYSTEM_PROMPT, user_message)
    return _parse_json(raw)


# ── 公開 API ──────────────────────────────────────────────────────────────

def analyze_stocks(stocks_data: list[dict], top_n: int = 5, mode: str = "strategic") -> dict:
    """
    逐支股票分析後彙整篩選。
    mode: "intraday"（開盤分析）| "strategic"（趨勢分析）
    """
    client, cfg = _get_client()
    provider = os.getenv("AI_PROVIDER", "openai").lower()

    logger.info("AI 分析開始 → provider=%s model=%s mode=%s 股票數=%d top_n=%d",
                provider, cfg.model, mode, len(stocks_data), top_n)

    # Phase 1: 逐支分析
    individual_results: list[dict] = []
    for stock in stocks_data:
        sid = stock.get("stock_id", "?")
        try:
            result = _analyze_single_stock(client, cfg, provider, stock, mode)
            individual_results.append(result)
            logger.info("個股 %s 分析完成 → action=%s confidence=%s",
                        sid, result.get("action", "?"), result.get("confidence", "?"))
        except Exception as e:
            logger.error("個股 %s 分析失敗：%s", sid, e)

    if not individual_results:
        logger.warning("所有個股分析均失敗")
        return {"recommendations": [], "market_overview": "分析失敗", "_mode": mode}

    # Phase 2: 彙整篩選
    try:
        final = _select_top_stocks(client, cfg, provider, individual_results, top_n)
    except Exception as e:
        logger.error("彙整篩選失敗：%s — 直接回傳個股分析結果", e)
        final = {
            "market_overview": "（彙整失敗，以下為個股分析原始結果）",
            "recommendations": individual_results[:top_n],
            "avoid_stocks": [],
        }

    final["_mode"] = mode
    return final
