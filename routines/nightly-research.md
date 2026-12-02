# 每晚 · 02 策略研究 / Strategy Researcher

职责书：[bots/02-strategy-researcher.md](../bots/02-strategy-researcher.md)

## 步骤

1. 确认 `research` 到期。间隔是 24 小时。
2. 阅读上一班市场侦察留下的名单。名单外的代码不写。
3. 打开 `var/cycle.json` 的 `screens`。没有这份文件就先运行 `paperdesk demo`，再读它。不要自己估算夏普。
4. 对三条规则各写一段：均线交叉 / sma_cross，偏离回归 / band_revert，区间突破 / range_break。引用 `accepted` 和 `reasons`，不要改写。
5. 若你想提议第四条规则，单独放在「未实现」下面。在它写进 `src/paperdesk/strategies.py` 且验证官通过之前，不得进入账本。
6. 把说明交给验证官。不要在这一步宣布最终采用谁。

研究看的是检查段。留出段的盈亏不属于这一班。
