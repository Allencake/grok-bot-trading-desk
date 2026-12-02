# 暂停开关 / Kill switch

暂停是用户的决定。参谋长可以建议，风控官可以要求建议被听到，其他人不能自己关掉它，也不能用一句「已经平仓」代替命令。

## 打开

1. 复制 `.env.example` 为 `.env`（如果还没有）。
2. 确认 `TRADING_MODE=paper`。
3. 把 `KILL_SWITCH=false` 改成 `KILL_SWITCH=true`。不要改其他上限。
4. 运行：

   ```bash
   PYTHONPATH=src python3 -m paperdesk step
   ```

5. 已有的纸面持仓会被记平。新的纸面风险不会加上。`var/ledger.json` 里的 `halted` 应为 true。

研究回放 `paperdesk demo` 在同一个 `.env` 下也会保持空仓。这是预期行为。

## 关上

只有用户要重新开始纸面研究时才做：

1. 把 `KILL_SWITCH` 改回 `false`。
2. 运行 `PYTHONPATH=src python3 -m paperdesk reset`。这会删掉 `var/ledger.json` 和 `var/roster.json`，不会删 `data/demo`。
3. 再运行 `step` 或 `demo`。

`reset` 不代表之前的纸面记录是错的。它只是把向前账本清空，以便重新记。
