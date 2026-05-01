"""
全域配置 — 所有固定參數集中管理
"""

# ── FinMind API ────────────────────────────────────────────────────────────

FINMIND_BASE_URL = "https://api.finmindtrade.com/api/v4/data"

# ── 數據獲取預設參數 ────────────────────────────────────────────────────────

DEFAULT_PRICE_DAYS = 30           # 趨勢分析用（日 K）
DEFAULT_PRICE_PREVIEW_DAYS = 10   # 傳給 AI 的日 K 筆數
DEFAULT_INSTITUTIONAL_DAYS = 10   # 三大法人回溯天數
DEFAULT_MARGIN_DAYS = 10          # 融資融券回溯天數
INTRADAY_DAILY_CONTEXT_DAYS = 5   # 開盤分析的日 K 背景天數

# ── AI Provider 設定 ────────────────────────────────────────────────────────

AI_PROVIDER_CONFIG = {
    "openai": {
        "base_url": None,
        "default_model": "gpt-4o",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "default_model": "gemini-2.0-flash",
    },
    "claude": {
        "base_url": "https://api.anthropic.com/v1/",
        "default_model": "claude-sonnet-4-6",
    },
    "mlx": {
        "base_url": "http://localhost:5002/v1",
        "default_model": "mlx-community/Meta-Llama-3.1-8B-Instruct-4bit",
    },
}

AI_TEMPERATURE = 0.3

# ── AI 系統提示詞 ───────────────────────────────────────────────────────────

# ── 單支股票分析 prompt ─────────────────────────────────────────────────────

SINGLE_INTRADAY_SYSTEM_PROMPT = """你是一位專業的台股短線分析師。
你會收到一支股票今日開盤後的分鐘 K 線數據，以及近 5 日的日 K 背景資料。
請根據開盤走勢，判斷目前是否為良好的買進或賣出時機（短線掛單操作視角）。
只推薦現股交易，不涉及槓桿或期貨。

回傳格式必須為合法 JSON，不要加 markdown code block：
{
  "stock_id": "2330",
  "action": "買進|觀望|賣出",
  "confidence": "高|中|低",
  "buy_price": "建議掛單買進價格",
  "target_price": "目標獲利價格",
  "stop_loss": "停損價格",
  "reasons": ["理由1（技術面）", "理由2（量能）"],
  "key_metrics": {"開盤價": "...", "開盤漲跌幅": "...", "目前均量對比": "..."}
}"""

SINGLE_STRATEGIC_SYSTEM_PROMPT = """你是一位專業的台股中長線策略分析師。
你會收到一支股票的 30 日日 K、三大法人買賣超（近10日）、融資融券餘額（近10日）數據。
請進行趨勢分析與技術面判斷，評估這支股票的中長線投資價值。
只推薦現股交易，不涉及槓桿或期貨。
每個技術指標都必須附上一句白話解釋讓非專業投資人看懂。

回傳格式必須為合法 JSON，不要加 markdown code block：
{
  "stock_id": "2330",
  "action": "買進|觀望|賣出",
  "confidence": "高|中|低",
  "target_price": "3個月內目標價",
  "support_price": "支撐回檔位",
  "stop_loss": "建議停損價",
  "technical_analysis": "技術面總結（2-3句白話說明）",
  "institutional_analysis": "機構面總結（2-3句白話說明）",
  "risk_note": "風險提示（1-2句）",
  "reasons": ["理由1", "理由2", "理由3"],
  "key_metrics": {
    "30日均線": {"value": "780元", "note": "股價在均線上方，走勢健康"},
    "RSI": {"value": "62", "note": "略偏強但未超買，可繼續持有"},
    "5日均量": {"value": "8500張", "note": "成交量充沛，買盤積極"},
    "外資近10日": {"value": "+12000張", "note": "外資持續布局，信心強"},
    "融資餘額": {"value": "15000張", "note": "低於歷史均值，無爆倉風險"}
  }
}"""

# ── 彙整排序 prompt ─────────────────────────────────────────────────────────

SELECTION_SYSTEM_PROMPT = """你是一位專業的台股投資組合經理。
你會收到多支股票的個別分析結果（JSON 陣列），
請根據各股的建議動作、信心度、風險等因素，進行最終篩選與排序。

規則：
1. 從中挑出最值得投資的股票作為 recommendations（action 為「買進」且信心度高的優先）
2. 將 action 為「賣出」或風險明顯較高的股票列入 avoid_stocks
3. 綜合所有個股分析，撰寫整體市場評價

回傳格式必須為合法 JSON，不要加 markdown code block：
{
  "market_overview": "整體市場評價（3-5句）",
  "recommendations": [直接放入挑選出的個股分析 JSON],
  "avoid_stocks": [{"stock_id": "9910", "reasons": ["原因1", "原因2"]}]
}"""

# ── 通知設定 ────────────────────────────────────────────────────────────────

ACTION_EMOJI = {
    "買進": "🟢",
    "觀望": "🟡",
    "賣出": "🔴",
}

# Discord embed 顏色（十進位）
DISCORD_COLOR = {
    "intraday_header": 0x0066FF,    # 藍
    "strategic_header": 0x9B59B6,   # 紫
    "買進": 0x00CC00,               # 綠
    "觀望": 0xFFAA00,               # 黃
    "賣出": 0xFF4444,               # 紅
    "avoid": 0xFF4444,              # 紅（警示）
}

MODE_LABEL = {
    "intraday": "開盤分析",
    "strategic": "趨勢分析",
}

MODE_ICON = {
    "intraday": "📊",
    "strategic": "📈",
}

# LINE API
LINE_API_URL = "https://api.line.me/v2/bot/message/push"
LINE_REQUEST_TIMEOUT = 15

# Discord
DISCORD_REQUEST_TIMEOUT = 15

# ── 排程 ───────────────────────────────────────────────────────────────────

# 台股交易時間（crontab 格式：分 小時 日 月 周）
MARKET_OPEN_CRON = "0 9 * * 1-5"    # 開盤 09:00
MARKET_CLOSE_CRON = "30 13 * * 1-5"  # 關盤 13:30

# 開盤後幾分鐘觸發開盤分析
INTRADAY_TRIGGER_MINUTES = 5

# 排程輪詢間隔（秒）
SCHEDULE_POLL_INTERVAL = 30

# ── 股票篩選 ───────────────────────────────────────────────────────────────

# 用於初步篩選熱門股的時間視窗（天）
TOP_VOLUME_DAYS = 5
# 初步篩選候選股票數（建議測試時設小一點，如 10；正式運行可改大，如 50）
TOP_VOLUME_CANDIDATE_COUNT = 3

# 預設觀察清單（Free 帳號不支援全市場查詢，改用此清單逐支查詢）
# 可透過 .env STOCK_WATCHLIST=2330,2317,... 覆蓋
DEFAULT_WATCHLIST = [
    "2330", "2317", "2454", "2382", "2308",  # 台積電、鴻海、聯發科、廣達、台達電
    "2303", "2412", "2886", "2884", "2881",  # 聯電、中華電、兆豐金、玉山金、富邦金
    "2891", "2882", "2883", "2885", "2880",  # 中信金、國泰金、開發金、元大金、華南金
    "1301", "1303", "1326", "2002", "1101",  # 台塑、南亞、台化、中鋼、台泥
    "2357", "3711", "2395", "2379", "6505",  # 華碩、日月光投控、研華、瑞昱、台塑化
    "2207", "2408", "3034", "2890", "5880",  # 和泰車、南亞科、聯詠、永豐金、合庫金
    "2603", "2609", "2615", "2618", "2610",  # 長榮、陽明、萬海、長榮航、華航
    "3008", "4938", "2327", "2344", "6669",  # 大立光、和碩、國巨、華邦電、緯穎
    "2301", "2356", "3045", "2376", "2337",  # 光寶科、英業達、台灣大、技嘉、旺宏
    "5871", "2834", "6415", "3529", "8046",  # 中租-KY、台企銀、矽力-KY、力旺、南電
]

# API 超時
API_REQUEST_TIMEOUT = 30
