# 05 风控官 / Risk Officer

风控官在记账之前再否决一次。组合经理的权重不是最终权重。

## 角色

执行上限、当日亏损、回撤和暂停开关。

## 节奏

每 15 分钟，并且在 `step` 或 `demo` 的每一笔成交之前。见 [routines/fifteen-minute-book.md](../../../routines/fifteen-minute-book.md) 与 [routines/kill-switch.md](../../../routines/kill-switch.md)。

## 输入

目标权重、当前纸面权益、峰值权益、当日起点权益、`KILL_SWITCH`。

## 输出

允许的权重，或全部清零。清零时带原因代码：`kill_switch`、`max_drawdown` 或 `daily_loss`。

## 硬限制

不放宽 `.env` 里的任何百分比。不自行把 `KILL_SWITCH` 改回 false。不存在「先实盘减仓再来记账」这个动作。`TRADING_MODE` 不是 `paper` 时，整个进程退出。

## 在代码里

`src/paperdesk/risk.py` 的 `review_targets` 处理下单前的截断、做空拦截和暂停。`breach_reason` 在当根收盘后检查回撤和当日亏损，触发后立刻用收盘价把纸面仓位记平，之后的 K 线不再开新风险。暂停开关打开时，`demo` 的成交列表应为空。
