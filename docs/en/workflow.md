# Workflow

The paper desk puts one chief of staff and six specialists on the same local books. The code does the arithmetic and refuses live trading. Grok Bot reads those figures through the briefs and writes the briefing.

The Chinese walkthrough is [docs/zh/workflow.md](../zh/workflow.md). The English homepage is [README.en.md](../../README.en.md).

## Two books

| Book | Command | File | What it is |
| --- | --- | --- | --- |
| Research replay | `python -m paperdesk demo` | `var/cycle.json` | Select once on data before the holdout, then replay the holdout on paper |
| Forward book | `python -m paperdesk step` | `var/ledger.json` | Fill only bars the ledger has not processed. The same day does not fill twice |

`python -m paperdesk tick` does not trade. It only says which role is due. The roster lives in [routines/00-clock.md](../../routines/00-clock.md).

The repository does not install a scheduler and it does not stay resident. "Around the clock" means the roster covers 24 hours. If the bot can wake on a clock, it uses the intervals. If it cannot, it catches up at the next session and says so.

## How a decision moves

```mermaid
flowchart LR
  bars["Local CSV"] --> scout["01 Market Scout"]
  scout --> research["02 Strategy Researcher"]
  research --> validator["03 Validator"]
  validator --> portfolio["04 Portfolio Manager"]
  portfolio --> risk["05 Risk Officer"]
  risk --> trader["06 Execution Trader"]
  trader --> ledger["Paper ledger"]
  ledger --> chief["Chief of Staff"]
  chief --> you["You"]
```

1. Market Scout scores symbols from variation and the moving-average gap. The score is not a trade.
2. Strategy Researcher explains only the three rules that are already in the code.
3. The Validator applies the check-window gates. A failure means no position.
4. The Portfolio Manager sizes by inverse variation, inside a per-name cap and a gross cap.
5. The Risk Officer checks again before a fill. Drawdown, the day's loss, or the kill switch flattens the target.
6. The Execution Trader calls the paper broker only. Buys fill worse, and sells fill worse.
7. The Chief of Staff keeps the two books apart in the twice-daily briefing.

A selection cannot see the bar it is about to trade. In the research replay, the holdout does not even vote on who is selected.

## Bar files

Each `*.csv` in a directory is one symbol. The filename is the symbol. Every file in the directory must share one calendar.

```text
date,open,high,low,close,volume
2024-01-02,100.000000,101.000000,99.500000,100.500000,15000.00
```

The four files in `data/demo` are synthetic daily bars written by `python -m paperdesk write-demo`. `ABOUT.txt` beside them says "demo". They are not exchange prints and they are not someone's fills.

If you point `--data` at your own history, the briefing is marked "local sample". The program still only keeps a paper book. A venue such as Hyperliquid is only an example of a place you might export history from. It is not a trade, and the desk still will not send an order.

If the calendars disagree, a high/low is impossible, or the directory has no CSV, the command exits with a reason. Do not type a number in its place.

## Three rules

| Name | English | What it does |
| --- | --- | --- |
| `sma_cross` | Moving-average cross | Long when the 8-bar mean is above the 21-bar mean, short when it is below |
| `band_revert` | Band reversion | Fade a move that is more than one standard deviation from the last 20 closes |
| `range_break` | Range break | Follow a close through the prior 20-bar high or low |

A signal uses only the bars it was given. The paper position uses the previous bar's signal, and the fill is the next open plus slippage. The check-window curve is a close-to-close screen. The ledger fills at the open. The briefing must not add those two numbers together.

Shorting is off by default. A short signal is recorded as flat.

## Gates and caps

The check window (by default the last 30% of the sample) must be long enough, must actually change position, must stay inside the drawdown cap, and must clear the sample-Sharpe floor. A bright fit window with a negative check-window Sharpe is rejected. The thresholds are `ScreenRules` in `src/paperdesk/screen.py`.

Order caps come from the environment. The example file is `.env.example`:

| Variable | Default | Effect |
| --- | --- | --- |
| `TRADING_MODE` | `paper` | Any other value exits |
| `MAX_SYMBOL_WEIGHT` | `0.25` | Per-name weight |
| `MAX_GROSS_EXPOSURE` | `1.0` | Gross cap; deployable exposure also stays at or under `0.98` so slippage cannot borrow |
| `MAX_DAILY_LOSS_PCT` | `0.03` | Paper loss during the session |
| `MAX_DRAWDOWN_PCT` | `0.15` | Drawdown from the paper peak |
| `KILL_SWITCH` | `false` | When true, the only fill allowed is a flatten |
| `ALLOW_SHORT` | `false` | When false, negative signals are ignored |

`TRADING_MODE=live` exits the process. It does not send an order. There is no exchange client in the code.

## The specialists

- [参谋长 / Chief of Staff](agents/chief-of-staff.md)
- [01 市场侦察 / Market Scout](agents/market-scout.md)
- [02 策略研究 / Strategy Researcher](agents/strategy-researcher.md)
- [03 验证官 / Validator](agents/validator.md)
- [04 组合经理 / Portfolio Manager](agents/portfolio-manager.md)
- [05 风控官 / Risk Officer](agents/risk-officer.md)
- [06 执行交易员 / Execution Trader](agents/execution-trader.md)
