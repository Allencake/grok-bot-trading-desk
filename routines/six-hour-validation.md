# 每 6 小时 · 03 验证官 / Validator

职责书：[bots/03-validator.md](../bots/03-validator.md)

## 步骤

1. 确认 `validate` 到期。
2. 读 `var/cycle.json` 的 `screens` 与 `admissions`。文件缺失时先运行 `paperdesk demo`。
3. 逐条核对：`accepted` 为 false 的规则不得出现在 `admissions`。
4. 写出通过 / 未通过表，保留原因代码（`too_few_trades`、`drawdown`、`weak_check`、`divergence`、`short_check`）。
5. 无人通过时写「纸面目标为空」。不要放宽 `ScreenRules` 再跑一次来换一个更好看的表。
6. 把 `admissions` 交给组合经理。

检查段的夏普和回撤是样本统计。在简报里称它们为演示口径或本地样本口径，不要称它们为预期收益。
