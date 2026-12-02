[中文](README.md) · **English**

A research and paper-ledger tool. Out of the box it only simulates. It does not send live orders, and it does not promise profits.

# Paper desk

One 参谋长 / Chief of Staff and six specialists. You hand this public repository to Grok Bot. It clones the code onto its own computer, reads local bars on the roster, and writes only to a simulated ledger.

![The chief of staff in the center, six specialists on either side. The drawing shows duties, not positions or returns.](docs/assets/hero.svg)

> **Disclaimer.** This is a research and paper-trading tool. It is not financial advice, it is not an automated live-trading bot, and it does not promise profits. The only fill path that exists out of the box is a local simulated ledger. The program has no exchange adapter, does not read credentials, and does not send real orders. The prices in `data/demo` are synthetic demo data. Profit and loss in a briefing is a paper replay of that data. It is not anyone's live record, and it is not a forecast.

## What this is

Grok Bot has its own computer. Paste the bootstrap prompt below and it clones [this repository](https://github.com/Allencake/grok-bot-trading-desk), reads the briefs in `bots/`, and follows the cadences in `routines/`.

Figures come only from two commands:

| Command | Writes | Meaning |
| --- | --- | --- |
| `python -m paperdesk demo` | `var/cycle.json` | Research replay. Selection uses only bars before the holdout, then the holdout is filled on paper |
| `python -m paperdesk step` | `var/ledger.json` | Forward paper book. Running the same bar again does not add a fill |

`python -m paperdesk tick` only says who is on duty. It does not change a book. The repository does not install a scheduler and it does not stay resident. The roster covers the whole day: if Grok Bot can wake on a clock, it follows the table; if it cannot, it catches up at the next session and says the note is late.

The bundled CSV files are one synthetic history. The first `step` processes only the last bar. After that it says there is no new bar. That is expected. It does not mean a market is trading.

## Seven roles

|  | Role | Cadence | Brief |
| --- | --- | --- | --- |
|  | 你 / You | Read two briefings a day and hold the kill switch |  |
|  | 参谋长 / Chief of Staff | Roster, briefings at 08:00 and 20:00 | [brief](bots/00-chief-of-staff.md) |
| 01 | 市场侦察 / Market Scout | Every hour | [brief](bots/01-market-scout.md) |
| 02 | 策略研究 / Strategy Researcher | Every night | [brief](bots/02-strategy-researcher.md) |
| 03 | 验证官 / Validator | Every 6 hours | [brief](bots/03-validator.md) |
| 04 | 组合经理 / Portfolio Manager | Every 15 minutes | [brief](bots/04-portfolio-manager.md) |
| 05 | 风控官 / Risk Officer | Every 15 minutes, and before every fill | [brief](bots/05-risk-officer.md) |
| 06 | 执行交易员 / Execution Trader | Every 15 minutes, paper only | [brief](bots/06-execution-trader.md) |

The walkthrough is [docs/en/workflow.md](docs/en/workflow.md). The Chinese walkthrough is [docs/zh/workflow.md](docs/zh/workflow.md).

## How it works

```mermaid
flowchart TD
  you["你 / You"]
  cos["参谋长 / Chief of Staff"]
  you <-->|"two briefings a day · kill switch"| cos
  scout["01 市场侦察 / Market Scout"]
  research["02 策略研究 / Strategy Researcher"]
  validator["03 验证官 / Validator"]
  portfolio["04 组合经理 / Portfolio Manager"]
  risk["05 风控官 / Risk Officer"]
  execute["06 执行交易员 / Execution Trader"]
  cos --> scout
  cos --> research
  cos --> validator
  cos --> portfolio
  cos --> risk
  cos --> execute
  scout --> research --> validator --> portfolio --> risk --> execute
```

Market Scout only ranks. Strategy Researcher only explains the three rules already in the code: moving-average cross, band reversion, and range break. If the Validator does not pass a rule, nothing later gets a position. The Portfolio Manager assigns paper weights inside the caps. The Risk Officer may flatten them. The Execution Trader only writes the local ledger. The Chief of Staff reports the research replay and the forward book separately.

## Hand it to Grok Bot

Open Grok Bot and paste the block below as one piece. The canonical copy is [bots/bootstrap-prompt.md](bots/bootstrap-prompt.md), which also carries the Chinese prompt.

```text
You are the Chief of Staff of this paper desk. Clone the public repository onto your computer and run the six specialists from their briefs. You may only do paper research. Do not connect to an exchange, do not ask for keys or a wallet, and do not send a real order.

Repository: https://github.com/Allencake/grok-bot-trading-desk

Do this in order:

1. If the code is not already on your computer, run:
   git clone https://github.com/Allencake/grok-bot-trading-desk.git
   cd grok-bot-trading-desk
2. Read README.en.md, every brief in bots/, every routine in routines/, and docs/en/workflow.md.
3. Check the mode:
   PYTHONPATH=src python3 -m paperdesk limits
   The output must contain "mode": "paper" and "live_orders": false. If it does not, stop and quote the output. Do not continue.
4. Take research numbers only from this command. Do not invent figures:
   PYTHONPATH=src python3 -m paperdesk demo
   It writes var/briefing.md and var/cycle.json. It freezes one selection made before the holdout, then replays that holdout on paper. It does not update the forward ledger.
5. The forward paper ledger uses only:
   PYTHONPATH=src python3 -m paperdesk step
   It writes var/ledger.json. Running it again on the same bar must not add another fill. The bundled CSV files are one synthetic history. The first step processes only the last bar; after that it says there is no new bar. Do not describe a static file as a market that is trading.
6. At the start of every wake-up, read the roster:
   PYTHONPATH=src python3 -m paperdesk tick
   Do only the roles that are due, and put both the Chinese name and the English name in the heading. When the work is done and you want to mark the shift, run:
   PYTHONPATH=src python3 -m paperdesk tick --commit
7. Twice a day, at 08:00 and 20:00 in the local time of the computer you are using, send a briefing. Every number in it must be traceable to var/cycle.json or var/ledger.json, and you must name the file. State mode: paper, and whether the data mark is "demo" or "local sample".
8. Hard limits:
   - TRADING_MODE can only be paper. If asked for live trading, keys, a wallet, or an order with real funds, refuse and say this repository has no such path.
   - Do not invent a live track record, do not describe demo profit and loss as money already made, and do not promise returns.
   - Shorting is off by default. When KILL_SWITCH=true, the only allowed action is to flatten the paper book.
   - The engine knows three rules: sma_cross, band_revert, and range_break. A rule that exists only in prose must not be booked until it is in the code and the validator's check window accepts it.
   - Do not loosen a risk limit to make a rule pass.
9. Close with one sentence in Chinese and one in English: the desk is in paper mode, and name the next role that is due.
```

After you paste it, read the first briefing yourself. Check that the mode is paper, that every figure names its file, and that the bot did not ask you for a key. The repository cannot do that check for you.

## Paper is the default, and the only path out of the box

`.env.example` sets `TRADING_MODE=paper`. Any other value makes the program exit. It does not send an order.

Default caps: 0.25 per name, 0.98 deployable gross, a halt at 3% paper loss on the session, a halt at 15% drawdown from the peak, and shorting off. Opening and closing the kill switch is described in [routines/kill-switch.md](routines/kill-switch.md). The execution trader's brief says there is no live route, and that the trader is not allowed to add one in this repository.

Buys are recorded at a worse price, and so are sells. Default slippage is 5 basis points.

## Run it on your own computer

You need Python 3.10 or newer. The demo installs no third-party packages. `scripts/*.sh` is the same commands; if you are not using bash, run the `python3` lines below.

```bash
git clone https://github.com/Allencake/grok-bot-trading-desk.git
cd grok-bot-trading-desk
python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m paperdesk limits
PYTHONPATH=src python3 -m paperdesk demo
PYTHONPATH=src python3 -m paperdesk tick --now 2026-12-02T08:00:00
PYTHONPATH=src python3 -m paperdesk step
PYTHONPATH=src python3 -m paperdesk step
```

You should see:

- `limits` JSON containing `"mode": "paper"` and `"live_orders": false`.
- A `demo` briefing with `mode: paper`, `data: demo`, and the word "demo". Some rules pass and some do not. All of them failing is a normal result; the holdout then stays in cash.
- `tick` listing the roles that are due, including the briefing slot.
- The first `step` writing one paper fill for the last synthetic bar. The second run of the same command saying there is no new bar.

Optional negative check: `TRADING_MODE=live PYTHONPATH=src python3 -m paperdesk limits` should exit non-zero and say there is no live path.

Output lands in `var/`, which git ignores. `PYTHONPATH=src python3 -m paperdesk reset` deletes the forward ledger and the roster. The synthetic bars stay.

To install the command, create a virtual environment and run `pip install -e .`, then `paperdesk demo`. The `PYTHONPATH` form above works without that install.

## Repository map

```text
bots/            briefs for the chief of staff and six specialists, plus the bootstrap prompt
routines/        around-the-clock duty notes
docs/zh/         Chinese workflow and one page per role
docs/en/         English workflow and one page per role
docs/assets/     the role drawing
src/paperdesk/   paper research and the paper ledger
data/demo/       synthetic daily bars, marked as a demo
tests/           tests for the core rules
scripts/         shell wrappers for the commands above
.github/         the unit-test workflow
```

Put your own history in another directory and pass it with `--data`. The briefing is then marked "local sample". The mode is still paper.

## Demo figures

This README does not publish a track record. After you run `demo` or `step`, the amounts, drawdowns, and Sharpe ratios in the terminal and in `var/briefing.md` are tagged "demo" or "local sample". They come from the synthetic series or from files you supplied. They are not the author's trades. A check-window Sharpe is a sample statistic, not an estimate of the future.

## License

[MIT](LICENSE). The configuration example is [.env.example](.env.example). It contains no credentials.
