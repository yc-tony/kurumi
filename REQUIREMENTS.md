# Kurumi 台股 AI 推薦系統 — 產品需求文檔 (PRD)

**版本：** v1.0  
**日期：** 2026-04-30  
**維護者：** YuChen Tang  
**狀態：** 待開發

---

## 1. 項目概述

**目標：** 為現股波段交易投資人提供每日開盤和長期投資的決策支持系統。  
**範疇：** 台灣上市（TWSE）與上櫃（TPEx）股票的技術面與機構面分析。  
**交付物：** 兩種分析報告推送到 LINE 與 Discord：
- **開盤分析報告**：簡潔版，開盤前或開盤時推送
- **趨勢深度分析報告**：詳細版，交易結束後推送

---

## 2. 投資人風格與約束

| 項目 | 說明 |
|------|------|
| **交易類型** | 現股買賣，掛單等待買點和賣點，**不涉及槓桿、期貨、融資** |
| **持股策略** | 波段操作，短中長線結合 |
| **決策依據** | 技術面 + 機構面（三大法人、融資融券），**無基本面深度分析** |
| **目標客群** | 有交易經驗的個人投資人 |

---

## 3. 功能需求

### 3.1 兩種分析模式

#### **模式 A：開盤分析（Intraday Mode）**

**觸發時機：** 開盤後 5 分鐘（09:05）  
**推送形式：** 簡潔版報告  
**數據來源：**
- 今日分鐘 K 線（開盤至目前）
- 近 5 日日 K 背景（判斷是否異常）
- 前日收盤及開盤跳空幅度

**分析內容：**
1. **整體市場概況**（3-5 句話）
   - 大盤開盤走勢評價（上漲 / 下跌 / 震盪）
   - 開盤是否有反轉或延續信號

2. **推薦標的（3-5 支）**，每支包含：
   - 股票代號 + 股名
   - **操作建議**：「買進」/ 「觀望」/ 「賣出」（現股）
   - **信心度**：「高」/ 「中」/ 「低」
   - **買點價位**：掛單參考價
   - **賣點價位**：獲利目標價
   - **停損位**：風險控制點
   - **簡要理由**（2-3 句，技術面判斷）
     - 例：「開盤跳空上漲，在支撐線上，短線可試低接」
   - **關鍵數據**：
     - 開盤價 vs 前日收盤
     - 開盤以來的最高 / 最低
     - 目前成交量對比近 5 日均量

**推送格式：** 簡潔純文字（300-500 字），適合邊看盤邊讀

---

#### **模式 B：趨勢深度分析（Strategic Mode）**

**觸發時機：** 交易結束後（14:30 之後）或自訂時間  
**推送形式：** 詳細版報告  
**數據來源：**
- 30 日日 K 線（近期趨勢）
- 三大法人買賣超（近 10 日）
- 融資融券餘額（近 10 日）
- 技術指標（均線、RSI、MACD 等）

**分析內容：**
1. **市場綜合評價**（5-10 句話）
   - 中期趨勢判斷（向上 / 向下 / 盤整）
   - 機構動向評價（外資、投信、自營商）
   - 風險因子（融資快速增加 / 量能衰退 / 政策風險）

2. **推薦標的（5-10 支）**，每支包含：
   - 股票代號 + 股名
   - **操作建議**：「買進」/ 「觀望」/ 「賣出」
   - **信心度**：「高」/ 「中」/ 「低」
   - **目標價位**（3 個月內可能漲幅）
   - **回檔位置**（相對歷史均值的便宜程度）
   - **詳細理由**（5-8 句，包含）：
     - 技術面：近期走勢、均線狀態、技術指標讀數
     - 機構面：三大法人近 10 日淨買超情況、融資是否超過歷史均值
     - 風險：破支撐時的停損點、何時應該放棄這個標的
   - **關鍵指標說明表**：
     ```
     | 指標 | 讀數 | 解讀 |
     | 30日均線 | 100.5 | 近期在均線上方，走勢健康 |
     | RSI | 58 | 中性，無超買超賣 |
     | MACD | 正向 | 向上動能持續 |
     | 5日均量 | 5,000 張 | 成交量充沛 |
     | 外資近10日 | +3,000 張 | 持續買進 |
     | 融資餘額 | 15,000 張 | 在歷史均值以下，安全 |
     ```

3. **風險警示區**
   - 列出目前「應該避免」的股票（融資爆增、基本面惡化等）
   - 說明為何不推薦

**推送格式：** 詳細純文字（2,000-3,000 字），可分段或用表格，適合下班後仔細研究

---

### 3.2 推送管道與頻率

| 管道 | 簡潔版 | 詳細版 | 備註 |
|------|--------|--------|------|
| **LINE** | ✅ 開盤前或開盤時 | ✅ 交易結束後 | 用戶設定開啟 / 關閉 |
| **Discord** | ✅ 開盤前或開盤時 | ✅ 交易結束後 | 用戶設定開啟 / 關閉 |

**時間配置方式：** 用戶在 `.env` 中自訂
```dotenv
# 開盤分析推送時間（crontab 格式）
SCHEDULE_INTRADAY_TIME=0 9 * * 1-5    # 09:00（可改為 09:05）

# 趨勢分析推送時間（多個時間點）
SCHEDULE_STRATEGIC_TIMES=14:30,18:00,21:00

# 推送管道開關
LINE_ENABLED=true
DISCORD_ENABLED=true
```

---

## 4. 技術指標說明規範

**原則：** 不假設投資人懂技術分析。每個指標都要配「解讀」說明。

### 4.1 常用指標及解釋模板

#### **均線（MA）**
```
讀數：30 日均線 = 100.5 元，當前價 102 元
解讀：股價在 30 日均線上方，近期走勢向上。
      若跌破 100.5，表示短期動能弱化，可考慮減碼。
```

#### **相對強弱指數（RSI）**
```
讀數：RSI = 65
解讀：RSI 介於 0-100。
      < 30 = 超賣，可能反彈
      30-70 = 正常範圍
      > 70 = 超買，可能獲利了結
      目前 65，略偏強但未超買。
```

#### **MACD（指數平滑異同移動平均線）**
```
讀數：MACD 快線 = 0.5，慢線 = 0.2，信號 = 正向
解讀：快線在慢線上方且向上，表示短期買盤力道強。
      若快線跌破慢線，表示動能轉弱。
```

#### **成交量**
```
讀數：5 日均量 = 3,000 張，今日 4,500 張
解讀：成交量較均量增加 50%，表示人氣熱絡，買進信號較強。
      若成交量突然萎縮，表示漲勢可能受阻。
```

#### **三大法人買賣超**
```
讀數：外資近 10 日累計買超 5,000 張
解讀：外資持續買進，代表國際資金看好。
      若轉為賣超，可能是轉機信號。
```

#### **融資餘額**
```
讀數：融資餘額 20,000 張（歷史均值 15,000 張）
解讀：融資高於歷史均值，表示散戶積極融資做多。
      如果股價下跌，融資戶可能被迫認賠，風險較大。
```

### 4.2 指標顯示原則

- **簡潔版**：只顯示最關鍵的 2-3 個指標 + 結論
- **詳細版**：顯示完整指標表 + 每個指標的詳細解釋

---

## 5. 推送內容格式範本（Embed 富文本）

### 5.1 開盤分析簡潔版

#### **Discord Embed 格式**

```json
{
  "embeds": [
    {
      "title": "📊 台股開盤分析",
      "color": 3447003,
      "fields": [
        {
          "name": "分析時間",
          "value": "2026-04-30 09:05",
          "inline": false
        },
        {
          "name": "【整體開盤評價】",
          "value": "大盤開盤跳空上漲 0.8%，在昨日高點附近震盪。\n外資持續買進電子股，成交量較均量增加 20%。",
          "inline": false
        }
      ],
      "footer": {
        "text": "Kurumi 台股 AI 推薦系統"
      }
    },
    {
      "title": "🟢 2330 台積電",
      "color": 65280,
      "description": "**建議：買進** | 信心：高",
      "fields": [
        {
          "name": "操作價位",
          "value": "買點：780 元 | 目標：810 元 | 停損：765 元",
          "inline": false
        },
        {
          "name": "技術分析",
          "value": "✅ 開盤跳空上漲，在 30 日均線上方，短線動能強\n✅ 外資近 5 日持續買超",
          "inline": false
        },
        {
          "name": "開盤價",
          "value": "782 元 (+0.5%)",
          "inline": true
        },
        {
          "name": "目前均量",
          "value": "8,500 張",
          "inline": true
        }
      ]
    },
    {
      "title": "🟡 2454 聯發科",
      "color": 16776960,
      "description": "**建議：觀望** | 信心：中",
      "fields": [
        {
          "name": "操作價位",
          "value": "買點：1,150 元 | 目標：1,200 元 | 停損：1,120 元",
          "inline": false
        },
        {
          "name": "分析",
          "value": "開盤平盤，在關鍵支撐線附近猶豫。等待放量確認才推薦買進。",
          "inline": false
        }
      ]
    },
    {
      "title": "🔴 3008 大立光",
      "color": 16711680,
      "description": "**建議：賣出** | 信心：高",
      "fields": [
        {
          "name": "操作價位",
          "value": "賣點：1,950 元 | 停損：1,980 元",
          "inline": false
        },
        {
          "name": "風險信號",
          "value": "❌ 開盤跌破近 5 日均線，技術面轉弱\n❌ 融資餘額接近高檔，風險較大",
          "inline": false
        }
      ]
    }
  ]
}
```

#### **LINE Flex Message 格式**

```json
{
  "type": "flex",
  "altText": "台股開盤分析報告",
  "contents": {
    "type": "carousel",
    "contents": [
      {
        "type": "bubble",
        "body": {
          "type": "box",
          "layout": "vertical",
          "spacing": "md",
          "contents": [
            {
              "type": "text",
              "text": "📊 台股開盤分析",
              "weight": "bold",
              "size": "lg",
              "color": "#0066FF"
            },
            {
              "type": "text",
              "text": "2026-04-30 09:05",
              "size": "sm",
              "color": "#999999"
            },
            {
              "type": "separator",
              "margin": "md"
            },
            {
              "type": "box",
              "layout": "vertical",
              "spacing": "sm",
              "margin": "md",
              "contents": [
                {
                  "type": "text",
                  "text": "【整體開盤評價】",
                  "weight": "bold",
                  "size": "sm"
                },
                {
                  "type": "text",
                  "text": "大盤開盤跳空上漲 0.8%，在昨日高點附近震盪。外資持續買進電子股，成交量較均量增加 20%。",
                  "size": "xs",
                  "color": "#666666",
                  "wrap": true
                }
              ]
            }
          ]
        }
      },
      {
        "type": "bubble",
        "body": {
          "type": "box",
          "layout": "vertical",
          "spacing": "sm",
          "contents": [
            {
              "type": "box",
              "layout": "baseline",
              "spacing": "sm",
              "contents": [
                {
                  "type": "text",
                  "text": "🟢 2330",
                  "weight": "bold",
                  "size": "lg",
                  "flex": 1
                },
                {
                  "type": "text",
                  "text": "台積電",
                  "size": "sm",
                  "color": "#999999",
                  "flex": 2
                }
              ]
            },
            {
              "type": "box",
              "layout": "vertical",
              "margin": "md",
              "spacing": "sm",
              "contents": [
                {
                  "type": "box",
                  "layout": "baseline",
                  "spacing": "sm",
                  "contents": [
                    {
                      "type": "text",
                      "text": "建議",
                      "color": "#aaaaaa",
                      "size": "sm",
                      "flex": 1
                    },
                    {
                      "type": "text",
                      "text": "買進 [信心：高]",
                      "wrap": true,
                      "color": "#00AA00",
                      "size": "sm",
                      "flex": 4,
                      "weight": "bold"
                    }
                  ]
                },
                {
                  "type": "separator",
                  "margin": "sm"
                },
                {
                  "type": "box",
                  "layout": "baseline",
                  "spacing": "sm",
                  "contents": [
                    {
                      "type": "text",
                      "text": "買點",
                      "color": "#aaaaaa",
                      "size": "xs",
                      "flex": 1
                    },
                    {
                      "type": "text",
                      "text": "780 元",
                      "wrap": true,
                      "size": "xs",
                      "flex": 4
                    }
                  ]
                },
                {
                  "type": "box",
                  "layout": "baseline",
                  "spacing": "sm",
                  "contents": [
                    {
                      "type": "text",
                      "text": "目標",
                      "color": "#aaaaaa",
                      "size": "xs",
                      "flex": 1
                    },
                    {
                      "type": "text",
                      "text": "810 元",
                      "wrap": true,
                      "size": "xs",
                      "flex": 4
                    }
                  ]
                },
                {
                  "type": "box",
                  "layout": "baseline",
                  "spacing": "sm",
                  "contents": [
                    {
                      "type": "text",
                      "text": "停損",
                      "color": "#aaaaaa",
                      "size": "xs",
                      "flex": 1
                    },
                    {
                      "type": "text",
                      "text": "765 元",
                      "wrap": true",
                      "size": "xs",
                      "flex": 4
                    }
                  ]
                },
                {
                  "type": "separator",
                  "margin": "sm"
                },
                {
                  "type": "text",
                  "text": "✅ 開盤跳空上漲，在 30 日均線上方，短線動能強",
                  "size": "xs",
                  "color": "#00AA00",
                  "wrap": true,
                  "margin": "sm"
                },
                {
                  "type": "text",
                  "text": "✅ 外資近 5 日持續買超",
                  "size": "xs",
                  "color": "#00AA00",
                  "wrap": true
                }
              ]
            }
          ]
        }
      }
    ]
  }
}
```

---

### 5.2 趨勢分析詳細版

#### **Discord Embed 格式（主報告 + 標的卡片）**

```json
{
  "embeds": [
    {
      "title": "📈 台股趨勢深度分析",
      "color": 10181046,
      "fields": [
        {
          "name": "分析時間",
          "value": "2026-04-30 15:00",
          "inline": false
        },
        {
          "name": "【市場綜合評價】",
          "value": "近期大盤在 20,000 點震盪，外資淨買超台幣 80 億。電子股相對抗跌，金融股則有獲利了結壓力。融資餘額雖然回升，但仍在歷史均值以下，整體風險可控。",
          "inline": false
        },
        {
          "name": "推薦標的數",
          "value": "5 支",
          "inline": true
        },
        {
          "name": "應避免標的",
          "value": "2 支",
          "inline": true
        }
      ]
    },
    {
      "title": "🟢 2330 台積電（TOP 1）",
      "color": 65280,
      "description": "**建議：買進** | 信心：高",
      "fields": [
        {
          "name": "目標價位",
          "value": "900 元（相對近 3 月均價上漲 15%）| 回檔位：760 元",
          "inline": false
        },
        {
          "name": "技術面",
          "value": "30 日均線 780 元，股價 795 元，處於均線上方\nRSI = 62，略偏強但未超買；MACD 正向，向上動能持續",
          "inline": false
        },
        {
          "name": "機構面",
          "value": "外資近 10 日累計買超 12,000 張，投信也在布局\n融資餘額 15,000 張，在歷史均值以下，無爆倉風險",
          "inline": false
        },
        {
          "name": "⚠️ 風險點",
          "value": "若跌破 760 元，表示近期漲勢受挫，應減碼或賣出",
          "inline": false
        },
        {
          "name": "30日均線",
          "value": "780 元 ✅",
          "inline": true
        },
        {
          "name": "RSI",
          "value": "62 ✅",
          "inline": true
        },
        {
          "name": "成交量",
          "value": "8,500 張 ✅",
          "inline": true
        },
        {
          "name": "外資動向",
          "value": "+12,000 張 ✅",
          "inline": true
        },
        {
          "name": "融資餘額",
          "value": "15,000 張 ✅",
          "inline": true
        }
      ]
    },
    {
      "title": "❌ 應避免：9910 豐德",
      "color": 16711680,
      "fields": [
        {
          "name": "風險原因",
          "value": "❌ 融資餘額暴增至歷史新高，融資比率 > 40%\n❌ 股價破 200 日均線，技術面轉弱\n❌ 一旦下跌，融資戶集體認賠風險高",
          "inline": false
        }
      ]
    }
  ]
}
```

#### **LINE Flex Message 格式（Carousel 卡片輪播）**

```json
{
  "type": "flex",
  "altText": "台股趨勢深度分析報告",
  "contents": {
    "type": "carousel",
    "contents": [
      {
        "type": "bubble",
        "body": {
          "type": "box",
          "layout": "vertical",
          "spacing": "md",
          "contents": [
            {
              "type": "text",
              "text": "📈 台股趨勢分析",
              "weight": "bold",
              "size": "lg",
              "color": "#9B59B6"
            },
            {
              "type": "text",
              "text": "2026-04-30 15:00",
              "size": "sm",
              "color": "#999999"
            },
            {
              "type": "separator",
              "margin": "md"
            },
            {
              "type": "box",
              "layout": "vertical",
              "spacing": "sm",
              "margin": "md",
              "contents": [
                {
                  "type": "text",
                  "text": "【市場綜合評價】",
                  "weight": "bold",
                  "size": "sm"
                },
                {
                  "type": "text",
                  "text": "近期大盤在 20,000 點震盪，外資淨買超台幣 80 億。電子股相對抗跌，金融股則有獲利了結壓力。融資餘額雖然回升，但仍在歷史均值以下，整體風險可控。",
                  "size": "xs",
                  "color": "#666666",
                  "wrap": true
                }
              ]
            },
            {
              "type": "box",
              "layout": "horizontal",
              "margin": "md",
              "spacing": "sm",
              "contents": [
                {
                  "type": "box",
                  "layout": "vertical",
                  "flex": 1,
                  "contents": [
                    {
                      "type": "text",
                      "text": "推薦標的",
                      "size": "xs",
                      "color": "#aaaaaa"
                    },
                    {
                      "type": "text",
                      "text": "5 支",
                      "size": "lg",
                      "weight": "bold",
                      "color": "#00AA00"
                    }
                  ]
                },
                {
                  "type": "separator"
                },
                {
                  "type": "box",
                  "layout": "vertical",
                  "flex": 1,
                  "contents": [
                    {
                      "type": "text",
                      "text": "應避免",
                      "size": "xs",
                      "color": "#aaaaaa"
                    },
                    {
                      "type": "text",
                      "text": "2 支",
                      "size": "lg",
                      "weight": "bold",
                      "color": "#FF0000"
                    }
                  ]
                }
              ]
            }
          ]
        }
      },
      {
        "type": "bubble",
        "body": {
          "type": "box",
          "layout": "vertical",
          "spacing": "sm",
          "contents": [
            {
              "type": "box",
              "layout": "baseline",
              "spacing": "sm",
              "contents": [
                {
                  "type": "text",
                  "text": "🟢 2330",
                  "weight": "bold",
                  "size": "lg",
                  "flex": 1
                },
                {
                  "type": "text",
                  "text": "台積電",
                  "size": "sm",
                  "color": "#999999",
                  "flex": 2
                }
              ]
            },
            {
              "type": "text",
              "text": "買進 [信心：高]",
              "weight": "bold",
              "color": "#00AA00",
              "size": "sm",
              "margin": "sm"
            },
            {
              "type": "separator",
              "margin": "sm"
            },
            {
              "type": "box",
              "layout": "vertical",
              "margin": "md",
              "spacing": "xs",
              "contents": [
                {
                  "type": "text",
                  "text": "目標價",
                  "color": "#aaaaaa",
                  "size": "xs"
                },
                {
                  "type": "text",
                  "text": "900 元 (+15%)",
                  "weight": "bold",
                  "size": "sm"
                },
                {
                  "type": "text",
                  "text": "回檔位",
                  "color": "#aaaaaa",
                  "size": "xs",
                  "margin": "md"
                },
                {
                  "type": "text",
                  "text": "760 元 (支持位)",
                  "weight": "bold",
                  "size": "sm"
                }
              ]
            },
            {
              "type": "separator",
              "margin": "md"
            },
            {
              "type": "box",
              "layout": "vertical",
              "margin": "md",
              "spacing": "sm",
              "contents": [
                {
                  "type": "text",
                  "text": "【技術面】",
                  "weight": "bold",
                  "size": "xs"
                },
                {
                  "type": "text",
                  "text": "30日均線 780 元，股價 795 元，處於均線上方。RSI = 62，略偏強但未超買。",
                  "size": "xs",
                  "wrap": true,
                  "color": "#00AA00"
                },
                {
                  "type": "text",
                  "text": "【機構面】",
                  "weight": "bold",
                  "size": "xs",
                  "margin": "md"
                },
                {
                  "type": "text",
                  "text": "外資近 10 日累計買超 12,000 張。融資餘額 15,000 張，在歷史均值以下。",
                  "size": "xs",
                  "wrap": true,
                  "color": "#00AA00"
                },
                {
                  "type": "text",
                  "text": "【風險】",
                  "weight": "bold",
                  "size": "xs",
                  "margin": "md"
                },
                {
                  "type": "text",
                  "text": "若跌破 760 元，應減碼或賣出。",
                  "size": "xs",
                  "wrap": true,
                  "color": "#FF6600"
                }
              ]
            }
          ]
        }
      }
    ]
  }
}
```

---

### 5.3 格式規範說明

| 平台 | 格式 | 優勢 | 用法 |
|------|------|------|------|
| **Discord** | Embed（JSON） | 色彩豐富、結構清晰、支持多欄位 | 開盤版用 1 個 header + 3 個標的 embeds；詳細版用 1 個 header + 5 個標的 embeds |
| **LINE** | Flex Message | 卡片式輪播、移動端友善、互動感強 | Carousel 輪播，第一張是市場概況，後續每張一個標的 |

**色彩編碼：**
- 🟢 買進：綠色（#00AA00 / 65280）
- 🟡 觀望：黃色（#FFAA00 / 16776960）
- 🔴 賣出：紅色（#FF0000 / 16711680）
- ⚠️ 警示：橙色（#FF6600）
- ℹ️ 資訊：藍色（#0066FF）
- 📊 標題：紫色（#9B59B6）

---

## 6. 數據與 API 說明

### 6.1 數據來源
- **FinMind API**：台股 K 線、機構持股、融資融券
- **AI 分析**：OpenAI / Gemini / Claude / 本機 MLX

### 6.2 數據更新頻率
| 數據類型 | 更新頻率 |
|---------|---------|
| 分鐘 K 線 | 實時（盤中每分鐘） |
| 日 K 線 | 每日 14:30 後 |
| 三大法人 | 每日 17:00 後 |
| 融資融券 | 每日 18:00 後 |

---

## 7. 配置與推送時間管理

**用戶可在 `.env` 中自訂：**

```dotenv
# 開盤分析（簡潔版）推送時間
SCHEDULE_INTRADAY_TIME=0 9 * * 1-5      # 09:00，或改為 09:05

# 趨勢分析（詳細版）推送時間（多個時段用逗號分隔）
SCHEDULE_STRATEGIC_TIMES=14:30,18:00,21:00

# 推送管道
LINE_ENABLED=true
DISCORD_ENABLED=true

# 篩選參數
STOCK_TOP_N=5                # 簡潔版推薦幾支
STOCK_DETAILED_TOP_N=10      # 詳細版推薦幾支
STOCK_MARKET=TWSE            # TWSE（上市）/ TPEx（上櫃）
```

---

## 8. 未來功能（Phase 2）

本 Phase 暫不實現，在另一個 Job 中開發：

- **目標股票池管理**：用戶自訂想追蹤的股票清單
- **自訂過濾規則**：如「融資比例 < 20%」、「外資持續買超」等
- **績效回測**：統計過去 N 周推薦的勝率 / 勝敗比
- **風險告示**：根據市場波動率動態調整推薦風險等級

---

## 9. 成功指標

| 指標 | 目標 | 備註 |
|------|------|------|
| **推送準時率** | > 95% | 不遲到、不漏推 |
| **推薦勝率** | > 55% | 短線以開盤 5 日內漲幅計 |
| **用戶操作轉化率** | > 30% | 推薦後用戶實際下單的比例 |
| **報告易讀性** | > 4/5 | 用戶無需看教程就能理解 |
| **系統穩定性** | > 99% | 月度宕機時間 < 1 小時 |

---

## 10. 變更日誌

| 版本 | 日期 | 變更內容 |
|------|------|---------|
| v1.0 | 2026-04-30 | 初稿完成，定義兩種分析模式 + 推送格式 |
| v1.1 | 2026-04-30 | 依需求完成程式翻修：雙模式分析、Embed 富文本通知、openai provider 修正 |

---

**下一步：** 工程師根據本 PRD 開發 AI 提示詞、數據管道、推送邏輯。
