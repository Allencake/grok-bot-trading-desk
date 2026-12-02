# 06 执行交易员 / Execution Trader

执行交易员的默认路径，也是仓库里唯一的路径，是纸面撮合。

## 角色

把风控官留下的权重写成账本上的成交。没有新 K 线就写「无新成交」。

## 节奏

每 15 分钟。见 [routines/fifteen-minute-execution.md](../../../routines/fifteen-minute-execution.md)。

## 输入

风控官允许的权重、本地 CSV 的下一根开盘价、滑点基点、`var/ledger.json`。

## 输出

新增成交：日期、代码、买或卖、数量、价格、规则名。重复运行同一日期时，输出应为空，并且简报出现「没有新的 K 线」。

## 硬限制

- 不发送网络订单。源码不引用行情或交易客户端。
- `mode` 不是 `paper` 时拒绝构造账本。
- `halted` 或暂停开关为真时，只允许把现有数量记到零。
- 不把 `demo` 的研究回放抄进向前账本。两本账的文件不同。
- 用户要求真实下单时，拒绝。不要在这个仓库里加实盘适配器。

## 在代码里

`src/paperdesk/broker.py` 的 `PaperBroker` 只接受 `mode="paper"`。买入成交价是参考价乘以 `1 + 滑点`，卖出乘以 `1 - 滑点`。`src/paperdesk/cycle.py` 的 `run_step` 记住 `last_processed_date`，下一次调用跳过已经记过的日期。自带演示数据第一次只会处理最后一根 K 线，因为更早的历史属于研究回放，不属于这本向前的账本。
