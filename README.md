# 市场情绪仪表盘 · Market Mood Monitor

美股、A股、加密货币、黄金四个市场的情绪评分（0 = 极度恐慌，100 = 极度贪婪），每小时自动更新，中英双语。

Hourly 0–100 sentiment scores for US stocks, China A-shares, crypto and gold, in Chinese and English.

## 工作方式 / How it works

```
GitHub Actions (每小时 / hourly)
  └─ python -m pipeline.build
       ├─ 抓取各市场指标 → 换算成 0–100 分 → 等权平均
       ├─ Google News 标题 → FinBERT 情绪打分
       └─ 写出 site/data/latest.json, history.json
  └─ 状态保存到 `data` 分支（每小时快照、A股涨停池历史、缓存）
  └─ 部署 site/ 到 GitHub Pages
```

| 市场 Market | 指标 Indicators | 来源 Sources |
|---|---|---|
| 美股 US | 标普500 动量、VIX、VIX/VIX3M、股债避险、垃圾债利差、行业广度、新闻 | Yahoo Finance, FRED, Google News |
| A股 China | 沪深300 动量、成交量、波动率、融资余额、上涨家数占比、涨跌停比、封板率、最高连板、新闻 | 新浪 / 东方财富, Google News (中文) |
| 加密 Crypto | 恐惧贪婪指数、BTC 动量、资金费率、DVOL、新闻 | alternative.me, Yahoo, Hyperliquid, Deribit |
| 黄金 Gold | 金价动量、RSI、CFTC 净多头、GVZ、新闻 | Yahoo, CFTC |

**打分**：多数指标取当前值在过去约 3 年中的百分位（恐慌类指标反转），本身就是 0–100 的指标直接采用；市场总分为可用分项的等权平均。
新闻用 [ProsusAI/finbert](https://huggingface.co/ProsusAI/finbert)（英文）和 [yiyanghkust/finbert-tone-chinese](https://huggingface.co/yiyanghkust/finbert-tone-chinese)（中文）本地推理。

## 本地运行 / Run locally

```bash
python -m venv .venv && . .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python -m pipeline.build --state state --out site/data      # --no-news 跳过新闻
python -m http.server -d site 8000                          # 打开 http://localhost:8000
```

## 部署 / Deploy

1. 推送到 GitHub 公开仓库。
2. Settings → Pages → Source 选 **GitHub Actions**。
3. Actions → *Update sentiment* → Run workflow（之后每小时自动运行）。

注意：GitHub 会在公开仓库 60 天无活动后暂停定时任务，届时在 Actions 页面重新启用即可。

## 免责声明 / Disclaimer

仅供参考，不构成投资建议。For information only, not investment advice.
