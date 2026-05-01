# Kurumi — 台股 AI 推薦系統

每日在台股開盤時段自動分析熱門股票，透過 AI 給出買賣建議，並推送到 LINE 與 Discord。

## 功能

- **FinMind API** 取得台股即時與歷史數據（價格、三大法人、融資融券）
- **多 AI Provider** 支援，統一 OpenAI SDK 介面，可無痛切換：
  - OpenAI（GPT-4o 等）
  - Google Gemini
  - Anthropic Claude
  - 本機 MLX（mlx_lm server）
- **LINE + Discord 雙通知**，可各自獨立開關
- **所有設定集中在 `.env`**，無需改動程式碼
- **pm2** 管理程序，自動重啟、日誌分流

## 專案結構

```
kurumi/
├── src/
│   ├── data_fetcher.py   # FinMind 數據層
│   ├── ai_analyzer.py    # AI 分析層（多 provider）
│   ├── notifier.py       # 通知層（LINE + Discord）
│   └── scheduler.py      # 排程層（台股交易日時間判斷）
├── logs/                 # pm2 日誌輸出目錄
├── main.py               # 程式入口
├── ecosystem.config.js   # pm2 設定
├── requirements.txt
├── .env.example          # 設定範本
└── .env                  # 本機設定（不進 git）
```

## 快速開始

### 1. 建立虛擬環境並安裝依賴

```bash
python3.14 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. 設定環境變數

```bash
cp .env
```

編輯 `.env`，填入：

| 變數 | 說明 |
|------|------|
| `AI_PROVIDER` | `openai` / `gemini` / `claude` / `mlx` |
| `AI_MODEL` | 使用的模型名稱（留空使用預設值） |
| `OPENAI_API_KEY` | OpenAI API Key |
| `GEMINI_API_KEY` | Google Gemini API Key |
| `ANTHROPIC_API_KEY` | Anthropic Claude API Key |
| `MLX_BASE_URL` | 本機 MLX server URL（預設 `http://localhost:8080/v1`）|
| `FINMIND_API_KEY` | FinMind API Key（[申請連結](https://finmind.github.io/)）|
| `LINE_ENABLED` | `true` / `false` |
| `LINE_CHANNEL_ACCESS_TOKEN` | LINE Bot Channel Access Token |
| `LINE_USER_ID` | 接收訊息的 LINE User ID |
| `DISCORD_ENABLED` | `true` / `false` |
| `DISCORD_WEBHOOK_URL` | Discord Webhook URL |
| `SCHEDULE_CHECK_TIMES` | 執行時間，逗號分隔，例如 `09:00,10:30,12:00,13:00` |
| `SCHEDULE_TIMEZONE` | 時區，預設 `Asia/Taipei` |
| `STOCK_TOP_N` | 每次推薦幾支股票（預設 `5`）|
| `STOCK_MARKET` | `TWSE`（上市）或 `TPEx`（上櫃）|
| `STOCK_MIN_VOLUME` | 最低平均成交量（張），預設 `1000` |

### 3. 測試執行（立即跑一次）

```bash
source .venv/bin/activate
python main.py --run-now
```

### 4. 透過 pm2 啟動（正式執行）

```bash
pm2 start ecosystem.config.js
pm2 save        # 保存設定，系統重啟後自動拉起
pm2 startup     # 設定開機自啟（依提示執行輸出的指令）
```

常用 pm2 指令：

```bash
pm2 status          # 查看狀態
pm2 logs kurumi     # 查看日誌
pm2 restart kurumi  # 重啟
pm2 stop kurumi     # 停止
```

## AI Provider 切換

只需修改 `.env` 中的 `AI_PROVIDER` 與對應 API Key，無需改動程式碼：

```dotenv
# 切換至 Claude
AI_PROVIDER=claude
AI_MODEL=claude-sonnet-4-6
ANTHROPIC_API_KEY=sk-ant-...

# 切換至 Gemini
AI_PROVIDER=gemini
AI_MODEL=gemini-2.0-flash
GEMINI_API_KEY=AIza...

# 切換至本機 MLX
AI_PROVIDER=mlx
MLX_BASE_URL=http://localhost:8080/v1
MLX_MODEL=mlx-community/Llama-3-8B-Instruct-4bit
```

## 通知格式範例

```
📊 台股推薦報告｜2026-04-30 09:00
──────────────────────────────
【市場概況】
今日外資持續買超電子族群，成交量明顯放大...

1. 🟢 2330 — 買進（信心：高）
   目標價：1050　停損：980
   • 外資連續5日買超，累計買超金額達 120 億
   • 突破前高壓力，成交量同步放大
   關鍵數據：
     最新收盤：1020
     5日均量：45,000 張
```

## 注意事項

- 本系統僅供參考，不構成投資建議，投資有風險，請自行判斷
- FinMind 免費方案有 API 請求次數限制，建議申請付費方案供正式使用
- LINE Notify 已於 2025/3/31 停止服務，本專案改用 LINE Messaging API
