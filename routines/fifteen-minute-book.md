# 每 15 分钟 · 04 组合经理 / Portfolio Manager 与 05 风控官 / Risk Officer

两份职责书：

- [bots/04-portfolio-manager.md](../bots/04-portfolio-manager.md)
- [bots/05-risk-officer.md](../bots/05-risk-officer.md)

这两班共用 15 分钟的格子，但先组合、后风控，不能并成一个「觉得合理」的数字。

## 组合经理

1. 确认 `portfolio` 到期。
2. 只给 `admissions` 里的代码分配权重。
3. 读 `ending_weights`。单名超过下单上限的，先看是不是收盘标价漂移。漂移就照实说明；若是下单本身超过上限，停下来，不要用。
4. 负权重在默认配置下不该出现。出现了就交给风控官，不要自己改成空头。

## 风控官

1. 确认 `risk` 到期。即使组合经理这一班被跳过，只要有人准备记账，你也要看。
2. 运行 `PYTHONPATH=src python3 -m paperdesk limits`，核对 `mode` 是 `paper`，`live_orders` 是 `false`。
3. 读 `halted` 和 `halt_notes`。`halted` 为 true 时，这一班的结论是清零，不是「减小一点继续拿」。
4. 不要修改 `.env` 里的上限。你能建议的唯一开关是 `KILL_SWITCH=true`，做法见 [kill-switch.md](kill-switch.md)。

两班都结束后，把允许的权重交给执行交易员。
