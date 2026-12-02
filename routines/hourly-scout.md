# 每小时 · 01 市场侦察 / Market Scout

职责书：[bots/01-market-scout.md](../bots/01-market-scout.md)

## 步骤

1. 确认 `paperdesk tick` 的 `due` 里有 `scout`。没有就停。
2. 若距离上次 `paperdesk demo` 已经换过数据文件，或还没有 `var/cycle.json`，运行：

   ```bash
   PYTHONPATH=src python3 -m paperdesk demo
   ```

3. 只读 `var/cycle.json` 的 `scout` 和 `latest_scout`。
4. 用中文写出排序，并附上英文角色名。每个数字旁边标「演示」或「本地样本」。写明评分不是买卖指令。
5. 把研究名单交给策略研究。`skipped` 里的代码这一轮不研究。
6. 不要因为最新观察的分数变了，就回头改已经写进 `admissions` 的筛选。

没有新的 CSV 行时，仍可以重读上一份侦察，但要写「行情文件没有新的 K 线」。
