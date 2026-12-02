**中文** · [English](README.en.md)

研究与纸面记账工具。开箱只做模拟，不会实盘下单，也不承诺收益。

# 纸面交易台

一位参谋长 / Chief of Staff，加上六名专员。你把这个公开仓库交给 Grok Bot，它在自己的电脑上克隆代码、按值班表阅读本地 K 线，并只在模拟账本里记账。

![参谋长居中，六名专员分列两侧。这是职责关系，不是持仓或收益。](docs/assets/hero.svg)

> **免责声明。** 这是研究和纸面交易工具，不是投资建议，不是自动实盘机器人，也不承诺收益。默认并且在开箱状态下唯一的成交方式，是本地模拟账本。程序没有交易所适配器，不会读取密钥，也不会发送真实订单。`data/demo` 里的价格是合成的演示数据。简报里的盈亏是这段数据上的纸面复盘，不是任何人的实盘记录，也不能外推成未来结果。

## 这是什么

Grok Bot 有自己的电脑。你把下面的启动提示贴给它，它会克隆 [这个仓库](https://github.com/Allencake/grok-bot-trading-desk)，阅读 `bots/` 里的职责书，并按 `routines/` 的节奏工作。

数字只来自两个命令：

| 命令 | 写入 | 含义 |
| --- | --- | --- |
| `python -m paperdesk demo` | `var/cycle.json` | 研究回放。筛选只用留出段之前的数据，然后把留出段走一遍纸面成交 |
| `python -m paperdesk step` | `var/ledger.json` | 向前的纸面账本。同一根 K 线再跑一次不会多记一笔 |

`python -m paperdesk tick` 只回答谁该上班，不改账本。仓库不安装定时任务，也没有常驻进程。值班表覆盖一整天：Grok Bot 若能按时间醒来就按表执行，若不能就在下一次会话补班，并写明是补交。

自带的 CSV 是一整段合成历史。第一次 `step` 只处理最后一根，之后会说没有新的 K 线。那是预期行为，不是市场正在成交。

## 七个角色

| 编号 | 角色 | 节奏 | 职责书 |
| --- | --- | --- | --- |
|  | 你 / You | 每天读两次简报，握住暂停开关 |  |
|  | 参谋长 / Chief of Staff | 排班，08:00 与 20:00 简报 | [职责书](bots/00-chief-of-staff.md) |
| 01 | 市场侦察 / Market Scout | 每小时 | [职责书](bots/01-market-scout.md) |
| 02 | 策略研究 / Strategy Researcher | 每晚 | [职责书](bots/02-strategy-researcher.md) |
| 03 | 验证官 / Validator | 每 6 小时 | [职责书](bots/03-validator.md) |
| 04 | 组合经理 / Portfolio Manager | 每 15 分钟 | [职责书](bots/04-portfolio-manager.md) |
| 05 | 风控官 / Risk Officer | 每 15 分钟，且每笔记账之前 | [职责书](bots/05-risk-officer.md) |
| 06 | 执行交易员 / Execution Trader | 每 15 分钟，仅纸面 | [职责书](bots/06-execution-trader.md) |

流程说明：[docs/zh/workflow.md](docs/zh/workflow.md)。英文对照：[docs/en/workflow.md](docs/en/workflow.md)。

## 怎么协作

```mermaid
flowchart TD
  you["你 / You"]
  cos["参谋长 / Chief of Staff"]
  you <-->|"每天两次简报 · 暂停开关"| cos
  scout["01 市场侦察 / Market Scout"]
  research["02 策略研究 / Strategy Researcher"]
  validator["03 验证官 / Validator"]
  portfolio["04 组合经理 / Portfolio Manager"]
  risk["05 风控官 / Risk Officer"]
  execute["06 执行交易员 / Execution Trader"]
  cos --> scout
  cos --> research
  cos --> validator
  cos --> portfolio
  cos --> risk
  cos --> execute
  scout --> research --> validator --> portfolio --> risk --> execute
```

市场侦察只排序。策略研究只解释代码里已有的三条规则：均线交叉、偏离回归、区间突破。验证官不通过，后面就没有仓位。组合经理在上限内分配纸面权重。风控官可以清零。执行交易员只写本地账本。参谋长把研究回放和向前账本分开汇报。

## 交给 Grok Bot

打开 Grok Bot，把下面这一段整段贴进去。权威副本也在 [bots/bootstrap-prompt.md](bots/bootstrap-prompt.md)，那里同时有英文版。

```text
你是纸面交易台的参谋长 / Chief of Staff。把这个公开仓库克隆到你这台电脑上，按职责书运转六名专员。你只能做纸面研究。不要连接任何交易所，不要索要密钥或钱包，不要发送真实订单。

仓库：https://github.com/Allencake/grok-bot-trading-desk

按这个顺序做：

1. 若还没有代码，执行：
   git clone https://github.com/Allencake/grok-bot-trading-desk.git
   cd grok-bot-trading-desk
2. 阅读 README.md、bots/ 下每一份职责书、routines/ 下每一份值班说明，以及 docs/zh/workflow.md。
3. 核对模式：
   PYTHONPATH=src python3 -m paperdesk limits
   输出必须包含 "mode": "paper" 和 "live_orders": false。否则停下来，向我原文报告，不要继续。
4. 研究回放只认这一条命令的输出，不要自己编数字：
   PYTHONPATH=src python3 -m paperdesk demo
   它写入 var/briefing.md 和 var/cycle.json。这是在留出段之前冻结一次筛选、再把留出段做纸面回放。它不写入向前的账本。
5. 向前的纸面账本只用：
   PYTHONPATH=src python3 -m paperdesk step
   它写入 var/ledger.json。同一根 K 线重复运行不得再记一笔。仓库自带的 CSV 是一段合成历史；第一次 step 只处理最后一根，之后会说没有新的 K 线。不要把静止的文件说成市场正在成交。
6. 每次醒来先看值班表：
   PYTHONPATH=src python3 -m paperdesk tick
   只做到期的角色，并在标题上写明该角色的中文名和英文名。做完若要销班，再运行：
   PYTHONPATH=src python3 -m paperdesk tick --commit
7. 每天按你这台电脑的本地时间，在 08:00 和 20:00 各给我一份简报。简报里的每个数字都要能在 var/cycle.json 或 var/ledger.json 里找到，并标明它来自哪一个文件。标明 mode: paper，以及数据是「演示」还是「本地样本」。
8. 硬限制：
   - TRADING_MODE 只能是 paper。我若要求实盘、密钥、钱包或用真实资金下单，你要拒绝，并说明这个仓库没有这条路径。
   - 不要发明实盘业绩，不要把演示盈亏说成已经赚到的钱，不要承诺收益。
   - 默认不做空。KILL_SWITCH=true 时只允许把纸面持仓记平。
   - 引擎里只有 sma_cross、band_revert、range_break 三条规则。口头上的新规则，在写进代码且验证官的检查段通过之前，不得记入纸面持仓。
   - 不要放宽风控上限来让某条规则通过。
9. 结束时用一句中文和一句英文告诉我：当前是纸面模式，下一班到期的角色是谁。
```

贴进去之后，你要自己看它的第一份简报：模式是不是 paper，数字有没有来源文件，它有没有在你没要求的情况下去要密钥。这些核对不能由仓库代做。

## 纸面是默认，也是唯一的开箱路径

`.env.example` 里 `TRADING_MODE=paper`。把它写成别的值时，程序直接退出，不会下单。

默认上限：单名权重 0.25，可部署总敞口 0.98，当日纸面亏损 3% 暂停，自峰值回撤 15% 暂停，不做空。暂停开关的打开和关上写在 [routines/kill-switch.md](routines/kill-switch.md)。执行交易员的职责书写明没有实盘通道，也不允许它在这个仓库里加一条。

买入按更差的价格记，卖出也按更差的价格记。滑点默认 5 个基点。

## 在自己的电脑上跑一遍

需要 Python 3.10 或更新版本。演示不安装第三方包。`scripts/*.sh` 只是同样的命令；不用 bash 时，直接运行下面的 `python3`。

```bash
git clone https://github.com/Allencake/grok-bot-trading-desk.git
cd grok-bot-trading-desk
python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m paperdesk limits
PYTHONPATH=src python3 -m paperdesk demo
PYTHONPATH=src python3 -m paperdesk tick --now 2026-12-02T08:00:00
PYTHONPATH=src python3 -m paperdesk step
PYTHONPATH=src python3 -m paperdesk step
```

你应当看到：

- `limits` 的 JSON 里有 `"mode": "paper"` 和 `"live_orders": false`。
- `demo` 的简报里有 `mode: paper`、`data: demo` 和「演示」。有的规则通过，有的不通过。全都不通过也正常，那时留出段保持现金。
- `tick` 列出到期角色，并说明简报班次。
- 第一次 `step` 给最后一根合成 K 线记一笔纸面账。第二次同一命令的简报里出现「没有新的 K 线」。

可选的反例：`TRADING_MODE=live PYTHONPATH=src python3 -m paperdesk limits` 应当以非零状态退出，并说明没有实盘通道。

生成物在 `var/`，已被 git 忽略。删掉向前账本和值班记录用 `PYTHONPATH=src python3 -m paperdesk reset`。合成行情还在。

若希望装成命令，可以另建虚拟环境后执行 `pip install -e .`，然后直接运行 `paperdesk demo`。不安装也能用上面的 `PYTHONPATH`。

## 仓库地图

```text
bots/            参谋长和六名专员的职责书，以及启动提示
routines/        全天值班说明
docs/zh/         中文流程和每个角色的说明
docs/en/         英文流程和每个角色的说明
docs/assets/     角色图
src/paperdesk/   纸面研究与记账
data/demo/       合成日线，标为演示
tests/           核心逻辑测试
scripts/         与上面命令等价的 shell
.github/         单元测试工作流
```

把自己的历史放进另一个目录，用 `--data` 指过去。简报会改标「本地样本」，模式仍然是 paper。

## 演示数字

README 不刊登一份成绩。运行 `demo` 或 `step` 之后，终端和 `var/briefing.md` 里的金额、回撤、夏普都带「演示」或「本地样本」。那些数字来自合成序列或你提供的本地文件，不是作者的交易记录。检查段夏普是样本统计，不是对未来的估计。

## 许可

[MIT](LICENSE)。配置示例是 [.env.example](.env.example)，里面没有密钥。
