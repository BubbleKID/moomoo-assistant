# MooMoo Assistant - Python MVP

一个最小可行原型（MVP）：
- 每天收盘后抓取两只股票的收盘价与涨跌幅（默认 `yfinance`，可选接入 MooMoo/Futu）。
- 根据设定的止盈/止损阈值判断是否提醒。
- 将结果通过 Discord Webhook 推送。
- 可选：对 `data/stocks.txt` 中的持仓用 AI 生成要点分析。

## 快速开始

1) 准备环境
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1  # Windows PowerShell
pip install -r requirements.txt
```

> 如果你使用 Git Bash 或 WSL：
> ```bash
> python -m venv .venv
> source .venv/bin/activate
> pip install -r requirements.txt
> ```

2) 配置环境变量，复制 `.env.example` 为 `.env` 并填写：
```powershell
Copy-Item .env.example .env
```

关键项：
- `DISCORD_WEBHOOK_URL`: 你的 Discord Webhook 地址
- `SYMBOLS`: 逗号分隔的股票列表（例如 `AAPL,MSFT` 或 `HK.00700` 取决于数据源）
- `TAKE_PROFIT_PCT` / `STOP_LOSS_PCT`: 止盈/止损百分比（如 5 / -3）
- `PROVIDER`: `yfinance` 或 `futu`（默认 `yfinance`）
- `RUN_AT`: 每天执行时间（24h，默认 `16:10`）
- `TIMEZONE`: 时区（默认 `Asia/Shanghai`）

3) 运行一次
```powershell
python .\main.py --once
```

4) 常驻按天调度（前台执行，可用于服务器）
```powershell
python .\main.py --serve
```

> Windows 本机建议使用「任务计划程序」每日定时运行：
> - 触发器：每日；开始时间设置为本地「收盘后几分钟」
> - 操作：`python`，参数：`main.py --once`，起始于：仓库目录

## 使用 MooMoo / Futu（可选）
- 需要安装 OpenD 并在本地运行；并 `pip install futu-api`。
- 在 `.env` 中设置：
  - `PROVIDER=futu`
  - `FUTU_HOST=127.0.0.1`
  - `FUTU_PORT=11111`
  - `FUTU_MARKET=US` 或 `HK`
- 符号格式：`US.AAPL`、`HK.00700`。

## 规则说明
- 计算日涨跌幅：相对「前一收盘价」的百分比变化。
- 触发条件：
  - `change_pct >= TAKE_PROFIT_PCT` 触发止盈
  - `change_pct <= STOP_LOSS_PCT` 触发止损
- `ALWAYS_NOTIFY=false` 时，仅在有触发时推送；设为 `true` 可每天推送摘要。

## 目录结构
```
.
├─ main.py
├─ mvp/
│  ├─ config.py
│  ├─ rules.py
│  ├─ notify/
│  │  ├─ __init__.py
│  │  └─ discord.py
│  └─ providers/
│     ├─ __init__.py
│     ├─ base.py
│     ├─ yfinance_provider.py
│     └─ futu_provider.py  # 可选
├─ requirements.txt
├─ .env.example
└─ README.md
```

## 免责声明
仅供学习用途，非投资建议。请自行承担使用风险。

## AI 分析（可选）
- 依赖已包含 `openai`。
- 在 `.env` 中设置：
  - `OPENAI_API_KEY=你的APIKey`
  - `OPENAI_MODEL=gpt-4o-mini`（可改为其他兼容模型）
- 准备持仓文件 `data/stocks.txt`，示例：
  ```
  TSLL 44@34.44
  WMT 25@101.58
  ```
- 运行：
  ```powershell
  python .\main_ai.py --file data\stocks.txt
  ```
- 若设置了 `DISCORD_WEBHOOK_URL`，结果将推送到 Discord；否则会打印到控制台。
