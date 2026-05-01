"""
AI 分析層 — 支援多 provider，統一透過 OpenAI SDK 介面
Provider 設定由 .env 的 AI_PROVIDER 控制：
  openai  → OpenAI API
  gemini  → Google Gemini (OpenAI-compatible endpoint)
  claude  → Anthropic Claude (OpenAI-compatible endpoint)
  mlx     → 本機 MLX server (OpenAI-compatible)
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass

from openai import OpenAI

from src import config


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

    # 讀取 config 的預設值
    base_url = prov_cfg["base_url"]
    model = prov_cfg["default_model"]

    # .env 統一覆蓋：AI_BASE_URL 和 AI_MODEL（無論哪個 provider）
    env_base_url = os.getenv("AI_BASE_URL", "").strip()
    env_model = os.getenv("AI_MODEL", "").strip()

    if env_base_url:
        base_url = env_base_url
    if env_model:
        model = env_model

    # 決定使用的 API Key（按 provider 讀取）
    api_key_map = {
        "openai": os.getenv("OPENAI_API_KEY", ""),
        "gemini": os.getenv("GEMINI_API_KEY", ""),
        "claude": os.getenv("ANTHROPIC_API_KEY", ""),
        "mlx": "mlx",  # local server 不驗 key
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


# ── Prompt 建立 ────────────────────────────────────────────────────────────

# _SYSTEM_PROMPT 已移至 config.py


def _build_user_message(stocks_data: list[dict], top_n: int, mode: str) -> str:
    if mode == "intraday":
        intro = (
            f"以下是 {len(stocks_data)} 支股票的今日開盤分鐘 K 線及近期日 K 背景數據，"
            f"請挑選最多 {top_n} 支給出開盤操作建議。"
        )
    else:
        intro = (
            f"以下是 {len(stocks_data)} 支股票的歷史日 K、三大法人、融資融券數據，"
            f"請挑選最多 {top_n} 支給出中長線投資建議，並列出應避免的風險股。"
        )
    return f"{intro}\n\n股票數據：\n{json.dumps(stocks_data, ensure_ascii=False, indent=2)}"


# ── 公開 API ────────────────────────────────────────────────────────────────

def analyze_stocks(stocks_data: list[dict], top_n: int = 5, mode: str = "strategic") -> dict:
    """
    傳入股票數據，回傳 AI 分析結果 dict。
    mode: "intraday"（開盤分析）| "strategic"（趨勢分析）
    """
    client, cfg = _get_client()

    system_prompt = (
        config.INTRADAY_SYSTEM_PROMPT
        if mode == "intraday"
        else config.STRATEGIC_SYSTEM_PROMPT
    )

    response = client.chat.completions.create(
        model=cfg.model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": _build_user_message(stocks_data, top_n, mode)},
        ],
        temperature=config.AI_TEMPERATURE,
        response_format={"type": "json_object"},
    )

    raw = response.choices[0].message.content or "{}"
    try:
        result = json.loads(raw)
        result["_mode"] = mode
        return result
    except json.JSONDecodeError:
        return {"recommendations": [], "market_overview": raw, "parse_error": True, "_mode": mode}
