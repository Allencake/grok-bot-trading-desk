# 每 15 分钟 · 06 执行交易员 / Execution Trader

职责书：[bots/06-execution-trader.md](../bots/06-execution-trader.md)

这一班只改纸面账本。没有实盘命令。

## 步骤

1. 确认 `execute` 到期，并且风控官这一轮没有要求停。
2. 再看一次 `PYTHONPATH=src python3 -m paperdesk limits`。`mode` 不是 `paper` 就停止。
3. 运行：

   ```bash
   PYTHONPATH=src python3 -m paperdesk step
   ```

4. 读 `var/step.md`。
   - 若写着「没有新的 K 线」，向参谋长报告无新成交，结束。
   - 若有新的 `fills`，只转述 JSON 里的日期、代码、方向、数量和价格，并标明纸面。
5. 同一天再跑一次 `step` 应当不再增加 `fills`。如果增加了，停下来报告，不要继续值班。

`paperdesk demo` 不是这一班的成交。它的数字留在研究简报里，不能抄进 `ledger.json`。
