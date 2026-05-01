"""
排程層 — 台股交易日判斷 + 雙模式分析執行
所有時間參數均從 .env 讀取：
  SCHEDULE_CHECK_TIMES  = 09:00,10:30,14:30,21:00
  SCHEDULE_TIMEZONE     = Asia/Taipei
"""
from __future__ import annotations

import os
import time
from datetime import date, datetime, timedelta

import pytz
import schedule

from src import config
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

def run_analysis_job() -> None:
    tz_name = os.getenv("SCHEDULE_TIMEZONE", "Asia/Taipei")
    tz = pytz.timezone(tz_name)

    mode = _detect_mode(tz)
    market = os.getenv("STOCK_MARKET", "TWSE")
    min_vol = int(os.getenv("STOCK_MIN_VOLUME", "1000"))
    top_n = int(os.getenv("STOCK_TOP_N", "5"))

    print(f"[Scheduler] 分析模式：{mode}，取得熱門股票清單 (market={market})")
    candidates = get_top_volume_stocks(market=market, top_n=config.TOP_VOLUME_CANDIDATE_COUNT)

    print(f"[Scheduler] 取得 {len(candidates)} 支候選股，開始彙整數據...")
    stocks_data: list[dict] = []

    for sid in candidates:
        try:
            if mode == "intraday":
                summary = build_stock_summary_intraday(sid)
                price_key = "recent_daily"
            else:
                summary = build_stock_summary(sid)
                price_key = "price_history"

            prices = summary.get(price_key, [])
            if prices:
                avg_vol = sum(int(p.get("Trading_Volume", 0)) for p in prices) / len(prices)
                if avg_vol < min_vol:
                    continue
            stocks_data.append(summary)
        except Exception as e:
            print(f"[Scheduler] 取得 {sid} 數據失敗：{e}")

    if not stocks_data:
        print("[Scheduler] 無足夠數據，終止")
        return

    print(f"[Scheduler] 共 {len(stocks_data)} 支股票送入 AI 分析...")
    # analysis = analyze_stocks(stocks_data, top_n=top_n, mode=mode)
    #
    # print("[Scheduler] AI 分析完成，推送通知...")
    # send_analysis(analysis)
    print("[Scheduler] 完成")


# ── 排程設定 ────────────────────────────────────────────────────────────────

def start() -> None:
    """讀取 .env 設定，建立定時排程並阻塞執行"""
    raw_times = os.getenv("SCHEDULE_CHECK_TIMES", "09:00,14:30,21:00")
    check_times = [t.strip() for t in raw_times.split(",") if t.strip()]

    for t in check_times:
        schedule.every().day.at(t).do(run_analysis_job)
        print(f"[Scheduler] 已設定 {t} 執行")

    print(f"[Scheduler] 排程啟動，共 {len(check_times)} 個時間點")
    while True:
        schedule.run_pending()
        time.sleep(config.SCHEDULE_POLL_INTERVAL)
