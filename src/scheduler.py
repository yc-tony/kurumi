"""
排程層 — 台股交易日判斷 + 雙模式分析執行
所有時間參數均從 .env 讀取：
  SCHEDULE_CHECK_TIMES  = 09:00,10:30,14:30,21:00
  SCHEDULE_TIMEZONE     = Asia/Taipei
"""
from __future__ import annotations

import logging
import os
import time
from datetime import date, datetime, timedelta

import pytz
import schedule

from src import config

logger = logging.getLogger(__name__)
from src.data_fetcher import (
    build_stock_summary,
    build_stock_summary_intraday,
    get_top_volume_stocks,
)
from src.ai_analyzer import analyze_stocks
from src.notifier import send_analysis


# ── 交易日判斷 ──────────────────────────────────────────────────────────────

def _is_trading_day(today: date | None = None) -> bool:
    """簡易判斷：週一到週五視為交易日（假日不在此處理）"""
    d = today or date.today()
    return d.weekday() < 5  # 0=Mon … 4=Fri


def _parse_cron_time(cron_str: str) -> tuple[int, int]:
    """從 crontab 格式提取小時和分鐘，格式：分 小時 日 月 周"""
    parts = cron_str.strip().split()
    return int(parts[1]), int(parts[0])  # (hour, minute)


def _is_market_open(tz: pytz.BaseTzInfo) -> bool:
    """判斷現在是否在台股開盤時間"""
    now = datetime.now(tz)
    open_h, open_m = _parse_cron_time(config.MARKET_OPEN_CRON)
    close_h, close_m = _parse_cron_time(config.MARKET_CLOSE_CRON)
    open_t = now.replace(hour=open_h, minute=open_m, second=0, microsecond=0)
    close_t = now.replace(hour=close_h, minute=close_m, second=0, microsecond=0)
    return open_t <= now <= close_t


# ── 模式判斷 ────────────────────────────────────────────────────────────────

def _detect_mode(tz: pytz.BaseTzInfo) -> str:
    """
    判斷本次執行應跑哪種分析模式：
      intraday  — 開盤後 INTRADAY_TRIGGER_MINUTES 分鐘內
      strategic — 其餘時段（含非開盤時間、收盤後）
    """
    now = datetime.now(tz)
    open_h, open_m = _parse_cron_time(config.MARKET_OPEN_CRON)
    open_t = now.replace(hour=open_h, minute=open_m, second=0, microsecond=0)
    intraday_end = open_t + timedelta(minutes=config.INTRADAY_TRIGGER_MINUTES)

    if open_t <= now < intraday_end:
        return "intraday"
    return "strategic"


# ── 主任務 ──────────────────────────────────────────────────────────────────

# ── 測試用 mock 資料（LLM 測試完畢後移除，改回呼叫 FinMind API）──────────

_MOCK_STOCKS_DATA = [
    {
        "stock_id": "2337",
        "price_history": [
            {"date": "2026-04-17", "Trading_Volume": 119145758, "open": 139.0, "max": 141.0, "min": 130.5, "close": 131.0},
            {"date": "2026-04-20", "Trading_Volume": 98234561, "open": 132.0, "max": 135.0, "min": 130.0, "close": 134.5},
            {"date": "2026-04-21", "Trading_Volume": 87654321, "open": 134.0, "max": 136.5, "min": 133.0, "close": 135.0},
        ],
        "institutional_investors": [
            {"date": "2026-04-17", "name": "Foreign_Investor", "buy": 50000000, "sell": 30000000},
            {"date": "2026-04-20", "name": "Foreign_Investor", "buy": 45000000, "sell": 28000000},
        ],
        "margin_trading": [
            {"date": "2026-04-17", "MarginPurchaseBuy": 5000, "MarginPurchaseSell": 3000, "ShortSaleBuy": 200, "ShortSaleSell": 500},
            {"date": "2026-04-20", "MarginPurchaseBuy": 4500, "MarginPurchaseSell": 3500, "ShortSaleBuy": 300, "ShortSaleSell": 400},
        ],
    },
    {
        "stock_id": "2344",
        "price_history": [
            {"date": "2026-04-17", "Trading_Volume": 121007219, "open": 90.0, "max": 90.7, "min": 86.8, "close": 87.8},
            {"date": "2026-04-20", "Trading_Volume": 164660840, "open": 87.5, "max": 88.4, "min": 83.8, "close": 85.7},
            {"date": "2026-04-21", "Trading_Volume": 185988550, "open": 85.0, "max": 87.0, "min": 83.5, "close": 86.2},
        ],
        "institutional_investors": [
            {"date": "2026-04-17", "name": "Foreign_Investor", "buy": 80000000, "sell": 90000000},
            {"date": "2026-04-20", "name": "Foreign_Investor", "buy": 70000000, "sell": 85000000},
        ],
        "margin_trading": [
            {"date": "2026-04-17", "MarginPurchaseBuy": 8000, "MarginPurchaseSell": 6000, "ShortSaleBuy": 1000, "ShortSaleSell": 1500},
            {"date": "2026-04-20", "MarginPurchaseBuy": 7500, "MarginPurchaseSell": 7000, "ShortSaleBuy": 1200, "ShortSaleSell": 1300},
        ],
    },
]


def run_analysis_job() -> None:
    tz_name = os.getenv("SCHEDULE_TIMEZONE", "Asia/Taipei")
    tz = pytz.timezone(tz_name)

    mode = _detect_mode(tz)
    top_n = int(os.getenv("STOCK_TOP_N", "5"))

    # TODO: LLM 測試完畢後，取消下方註解並移除 _MOCK_STOCKS_DATA
    # market = os.getenv("STOCK_MARKET", "TWSE")
    # min_vol = int(os.getenv("STOCK_MIN_VOLUME", "1000"))
    #
    # logger.info("分析模式：%s，取得熱門股票清單 (market=%s)", mode, market)
    # candidates = get_top_volume_stocks(market=market, top_n=config.TOP_VOLUME_CANDIDATE_COUNT)
    #
    # logger.info("取得 %d 支候選股，開始彙整數據...", len(candidates))
    # stocks_data: list[dict] = []
    #
    # for sid in candidates:
    #     try:
    #         if mode == "intraday":
    #             summary = build_stock_summary_intraday(sid)
    #             price_key = "recent_daily"
    #         else:
    #             summary = build_stock_summary(sid)
    #             price_key = "price_history"
    #
    #         prices = summary.get(price_key, [])
    #         if prices:
    #             avg_vol = sum(int(p.get("Trading_Volume", 0)) for p in prices) / len(prices)
    #             if avg_vol < min_vol:
    #                 continue
    #         stocks_data.append(summary)
    #     except Exception as e:
    #         logger.error("取得 %s 數據失敗：%s", sid, e)
    #
    # if not stocks_data:
    #     logger.warning("無足夠數據，終止")
    #     return

    stocks_data = _MOCK_STOCKS_DATA
    logger.info("使用 mock 測試資料，共 %d 支股票", len(stocks_data))

    logger.info("共 %d 支股票送入 AI 分析...", len(stocks_data))
    analysis = analyze_stocks(stocks_data, top_n=top_n, mode=mode)
    logger.info("分析結果：%s", analysis)

    # send_analysis(analysis)
    logger.info("完成")


# ── 排程設定 ────────────────────────────────────────────────────────────────

def start() -> None:
    """讀取 .env 設定，建立定時排程並阻塞執行"""
    raw_times = os.getenv("SCHEDULE_CHECK_TIMES", "09:00,14:30,21:00")
    check_times = [t.strip() for t in raw_times.split(",") if t.strip()]

    for t in check_times:
        schedule.every().day.at(t).do(run_analysis_job)
        logger.info("已設定 %s 執行", t)

    logger.info("排程啟動，共 %d 個時間點", len(check_times))
    while True:
        schedule.run_pending()
        time.sleep(config.SCHEDULE_POLL_INTERVAL)
