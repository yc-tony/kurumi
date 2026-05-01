"""
Kurumi — 台股 AI 推薦系統
Entry point：載入 .env 後啟動排程
用法：
  python main.py              # 啟動排程（長駐）
  python main.py --run-now   # 立即執行一次分析（測試用）
"""
from __future__ import annotations

import argparse
import sys

from dotenv import load_dotenv

load_dotenv()  # 優先載入 .env

from src.logger import setup_logging
setup_logging()


def main() -> None:
    parser = argparse.ArgumentParser(description="Kurumi 台股 AI 推薦系統")
    parser.add_argument(
        "--run-now",
        action="store_true",
        help="忽略時間限制，立即執行一次分析（測試用）",
    )
    args = parser.parse_args()

    from src.scheduler import run_analysis_job
    run_analysis_job()
    sys.exit(0)

    # if args.run_now:
    #     from src.scheduler import run_analysis_job
    #     print("[Main] 立即執行一次分析...")
    #     run_analysis_job()
    #     sys.exit(0)
    #
    # from src.scheduler import start
    # start()


if __name__ == "__main__":
    main()
