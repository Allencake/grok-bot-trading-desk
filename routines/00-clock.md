# 值班表 / The clock

这张表是给 Grok Bot 的节奏，不是一个常驻进程。仓库不会在后台替你下单，也不会在你的电脑上安装定时任务。

The table is a cadence for Grok Bot. It is not a resident process. The repository does not place orders in the background and it does not install a scheduler.

## 你怎么使用这张表

1. 每次醒来先运行 `PYTHONPATH=src python3 -m paperdesk tick`。
2. `due` 里有谁，就打开谁的职责书和下面对应的值班说明，做完为止。
3. 做完以后如果要销班，再运行 `PYTHONPATH=src python3 -m paperdesk tick --commit`。
4. 如果你的 Grok Bot 能自己按时间醒来，就用表上的间隔。如果不能，就在会话开始时把错过的班补上，并在简报里写明「补交」。

`tick` 只回答谁到期。它不改账本。

## 两本账，不要混

| 命令 | 写入 | 含义 |
| --- | --- | --- |
| `paperdesk demo` | `var/cycle.json`、`var/briefing.md` | 研究回放。筛选冻结在留出段之前，然后回放留出段 |
| `paperdesk step` | `var/ledger.json`、`var/step.json` | 向前的纸面账本。只处理还没记过的 K 线 |
| `paperdesk tick` | 只有加了 `--commit` 才写 `var/roster.json` | 值班表 |

自带的 `data/demo` 是一整段合成历史。`step` 第一次只处理最后一根，之后会说没有新的 K 线。那不是故障。不要把静止文件说成市场正在成交。

## 班次

| 角色 | 间隔 | 说明 |
| --- | --- | --- |
| 01 市场侦察 / Market Scout | 60 分钟 | [hourly-scout.md](hourly-scout.md) |
| 02 策略研究 / Strategy Researcher | 24 小时 | [nightly-research.md](nightly-research.md) |
| 03 验证官 / Validator | 6 小时 | [six-hour-validation.md](six-hour-validation.md) |
| 04 组合经理 / Portfolio Manager | 15 分钟 | [fifteen-minute-book.md](fifteen-minute-book.md) |
| 05 风控官 / Risk Officer | 15 分钟 | [fifteen-minute-book.md](fifteen-minute-book.md) |
| 06 执行交易员 / Execution Trader | 15 分钟 | [fifteen-minute-execution.md](fifteen-minute-execution.md) |
| 参谋长 / Chief of Staff | 每天 08:00 与 20:00 | [twice-daily-briefing.md](twice-daily-briefing.md) |
| 暂停 | 随时 | [kill-switch.md](kill-switch.md) |

时刻用运行 `paperdesk` 的那台电脑的本地时间。08:00 以前算前一天 20:00 那一班。
