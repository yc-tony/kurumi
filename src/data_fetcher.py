"""
FinMind API wrapper — 取得台股即時與歷史數據

Dataset 版本對照（依官方文件）：
  TaiwanStockPrice                    → 日 K（Free，帶 data_id）
  TaiwanStockKBar                     → 分 K（Sponsor，單日）
  TaiwanStockInstitutionalInvestorsBuySell → 三大法人（Free，帶 data_id）
  TaiwanStockMarginPurchaseShortSale  → 融資融券（Free，帶 data_id）

注意：不帶 data_id 查詢全市場需要 Backer/Sponsor 帳號。
"""
from __future__ import annotations

import logging
import os
from datetime import date, timedelta
from typing import Any

import requests

from src import config

logger = logging.getLogger(__name__)


def _get_token() -> str:
    return os.getenv("FINMIND_API_KEY", "")


def _request(dataset: str, params: dict[str, Any]) -> list[dict]:
    """
    統一 FinMind GET /data 請求。
    Token 放在 Authorization header（官方規範），不作為 query param。
    """
    token = _get_token()
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    payload = {"dataset": dataset, **params}
    logger.info("FinMind API 請求 → dataset=%s params=%s", dataset, params)
    resp = requests.get(
        config.FINMIND_BASE_URL,
        params=payload,
        headers=headers,
        timeout=config.API_REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()

    status = data.get("status")
    if status == 402:
        raise RuntimeError("FinMind API 用量超出上限（402），請確認帳號方案")
    if status != 200:
        raise RuntimeError(f"FinMind API error {status}: {data.get('msg')}")

    result = data.get("data", [])
    logger.info("FinMind API 回應 → dataset=%s HTTP=%d 筆數=%d", dataset, resp.status_code, len(result))
    return result


# ── 公開 API ────────────────────────────────────────────────────────────────


def get_stock_price(stock_id: str, days: int | None = None) -> list[dict]:
    """日 K — TaiwanStockPrice（Free，帶 data_id）"""
    if days is None:
        days = config.DEFAULT_PRICE_DAYS
    start = (date.today() - timedelta(days=days)).isoformat()
    return _request("TaiwanStockPrice", {
        "data_id": stock_id,
        "start_date": start,
    })


def get_stock_price_minute(stock_id: str) -> list[dict]:
    """
    分 K — TaiwanStockKBar（Sponsor，單日）
    欄位：date, minute, stock_id, open, high, low, close, volume
    """
    return _request("TaiwanStockKBar", {
        "data_id": stock_id,
        "start_date": date.today().isoformat(),
    })


def get_institutional_investors(stock_id: str, days: int | None = None) -> list[dict]:
    """三大法人買賣 — TaiwanStockInstitutionalInvestorsBuySell（Free，帶 data_id）"""
    if days is None:
        days = config.DEFAULT_INSTITUTIONAL_DAYS
    start = (date.today() - timedelta(days=days)).isoformat()
    return _request("TaiwanStockInstitutionalInvestorsBuySell", {
        "data_id": stock_id,
        "start_date": start,
    })


def get_margin_trading(stock_id: str, days: int | None = None) -> list[dict]:
    """融資融券 — TaiwanStockMarginPurchaseShortSale（Free，帶 data_id）"""
    if days is None:
        days = config.DEFAULT_MARGIN_DAYS
    start = (date.today() - timedelta(days=days)).isoformat()
    return _request("TaiwanStockMarginPurchaseShortSale", {
        "data_id": stock_id,
        "start_date": start,
    })


def get_top_volume_stocks(market: str = "TWSE", top_n: int = 50) -> list[str]:
    """
    從觀察清單中取出成交量前 N 的股票代號。

    Free 帳號不支援不帶 data_id 的全市場查詢（需 Backer/Sponsor），
    因此改為逐支查詢觀察清單中的個股（Free 皆可）。

    觀察清單優先讀取 .env 的 STOCK_WATCHLIST（逗號分隔股票代號），
    未設定則使用 config.DEFAULT_WATCHLIST。
    """
    raw_watchlist = os.getenv("STOCK_WATCHLIST", "").strip()
    if raw_watchlist:
        watchlist = [s.strip() for s in raw_watchlist.split(",") if s.strip()]
    else:
        watchlist = config.DEFAULT_WATCHLIST

    start = (date.today() - timedelta(days=config.TOP_VOLUME_DAYS)).isoformat()

    volume_map: dict[str, int] = {}
    for sid in watchlist:
        try:
            rows = _request("TaiwanStockPrice", {
                "data_id": sid,
                "start_date": start,
            })
            total_vol = sum(int(r.get("Trading_Volume", 0)) for r in rows)
            volume_map[sid] = total_vol
        except Exception as e:
            logger.error("取得 %s 成交量失敗：%s", sid, e)

    sorted_stocks = sorted(volume_map, key=lambda x: volume_map[x], reverse=True)
    return sorted_stocks[:top_n]


def build_stock_summary(stock_id: str) -> dict:
    """趨勢分析用：日 K + 三大法人 + 融資融券"""
    price = get_stock_price(stock_id)
    institutional = get_institutional_investors(stock_id)
    margin = get_margin_trading(stock_id)

    return {
        "stock_id": stock_id,
        "price_history": price[-config.DEFAULT_PRICE_PREVIEW_DAYS:] if price else [],
        "institutional_investors": institutional,
        "margin_trading": margin,
    }


def build_stock_summary_intraday(stock_id: str) -> dict:
    """
    開盤分析用：分 K（今日）+ 近 N 日日 K 背景。
    TaiwanStockKBar 需要 Sponsor 帳號。
    """
    minute_data = get_stock_price_minute(stock_id)
    recent_daily = get_stock_price(stock_id, days=config.INTRADAY_DAILY_CONTEXT_DAYS)

    return {
        "stock_id": stock_id,
        "minute_data": minute_data,
        "recent_daily": recent_daily,
    }
