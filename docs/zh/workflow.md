# 工作流程

纸面交易台把一位参谋长和六名专员放在同一套本地账本上。代码负责算数和拒绝实盘，Grok Bot 负责按职责书读这些数字并写成简报。

相关总览在仓库根目录的 [README.md](../../README.md)。英文流程在 [docs/en/workflow.md](../en/workflow.md)。

## 两本账

| 名字 | 命令 | 文件 | 用途 |
| --- | --- | --- | --- |
| 研究回放 | `python -m paperdesk demo` | `var/cycle.json` | 用留出段之前的数据做一次筛选，再把留出段走一遍纸面成交 |
| 向前账本 | `python -m paperdesk step` | `var/ledger.json` | 只给还没处理过的 K 线记一笔。同一天再跑不会重复 |

`python -m paperdesk tick` 不记账。它只说哪一个角色到期。值班说明在 [routines/00-clock.md](../../routines/00-clock.md)。

仓库不安装定时任务，也没有常驻进程。「全天」指的是值班表覆盖 24 小时：能定时就按表醒来，不能定时就在下一次会话补班。

## 一条决策怎么走

```mermaid
flowchart LR
  bars["本地 CSV"] --> scout["01 市场侦察"]
  scout --> research["02 策略研究"]
  research --> validator["03 验证官"]
  validator --> portfolio["04 组合经理"]
  portfolio --> risk["05 风控官"]
  risk --> trader["06 执行交易员"]
  trader --> ledger["纸面账本"]
  ledger --> chief["参谋长"]
  chief --> you["你"]
```

1. 市场侦察按波动和均线差给代码打分，取前几名。分数不是买卖。
2. 策略研究只解释三条已经写进代码的规则。
3. 验证官看检查段的闸门。不通过就没有仓位。
4. 组合经理按波动的倒数分配权重，并受到单名上限和总敞口上限约束。
5. 风控官在成交前再查一遍。回撤、当日亏损或暂停开关都会把目标清成零。
6. 执行交易员只调用纸面撮合。买入价比参考价更差，卖出价也更差。
7. 参谋长把两本账分开写进每天两次的简报。

筛选看不到它要成交的那一根 K 线。研究回放里，留出段甚至不参与「谁被选中」。

## 行情文件

目录里每个 `*.csv` 是一个代码，文件名就是代码。各文件必须共用同一串日期。

```text
date,open,high,low,close,volume
2024-01-02,100.000000,101.000000,99.500000,100.500000,15000.00
```

`data/demo` 里的四个文件是合成日线，由 `python -m paperdesk write-demo` 写出。旁边的 `ABOUT.txt` 写着「演示」。它们不是交易所行情，也不是某人的成交记录。

如果你自己放进一份历史 K 线，把目录传给 `--data`，简报会标成「本地样本」。程序仍然只做纸面记账。某个交易场所——例如 Hyperliquid——只是「你可以从哪里导出历史 K 线」的例子，不是买卖建议。

日期对不齐、高低价写反、或目录里没有 CSV 时，命令会退出并说明原因。不要用手填数字代替。

## 三条规则

| 代码名 | 中文 | 做什么 |
| --- | --- | --- |
| `sma_cross` | 均线交叉 | 8 根均线在 21 根之上为多，之下为空 |
| `band_revert` | 偏离回归 | 价格相对近 20 根偏离过大时，赌它回到均值 |
| `range_break` | 区间突破 | 收盘突破近 20 根的高低点 |

信号用截至当根为止的数据计算。纸面持仓用的是上一根的信号，成交价是下一根的开盘价再加滑点。检查段的盈亏曲线是收盘到收盘的近似，用来过闸门；账本里的成交是开盘价。两套数字故意分开，简报不要把它们加总。

默认不做空。空头信号记成观望。

## 闸门与上限

检查段（默认是样本内后 30%）要同时满足：K 线够长、仓位真的变化过、回撤不超上限、样本夏普不低于下限。拟合段看起来很好而检查段夏普为负，也会被拒绝。这些阈值在 `src/paperdesk/screen.py` 的 `ScreenRules`。

下单上限来自环境变量，示例在 `.env.example`：

| 变量 | 默认 | 作用 |
| --- | --- | --- |
| `TRADING_MODE` | `paper` | 其他值直接退出 |
| `MAX_SYMBOL_WEIGHT` | `0.25` | 单名权重 |
| `MAX_GROSS_EXPOSURE` | `1.0` | 总敞口；实际可部署不超过 `0.98`，给滑点留现金 |
| `MAX_DAILY_LOSS_PCT` | `0.03` | 当日纸面亏损 |
| `MAX_DRAWDOWN_PCT` | `0.15` | 自峰值回撤 |
| `KILL_SWITCH` | `false` | 打开后只许把纸面仓位记平 |
| `ALLOW_SHORT` | `false` | 关闭时忽略负信号 |

`TRADING_MODE=live` 时进程退出，不会下单。代码里没有交易所客户端。

## 专员说明

- [参谋长 / Chief of Staff](agents/chief-of-staff.md)
- [01 市场侦察 / Market Scout](agents/market-scout.md)
- [02 策略研究 / Strategy Researcher](agents/strategy-researcher.md)
- [03 验证官 / Validator](agents/validator.md)
- [04 组合经理 / Portfolio Manager](agents/portfolio-manager.md)
- [05 风控官 / Risk Officer](agents/risk-officer.md)
- [06 执行交易员 / Execution Trader](agents/execution-trader.md)
