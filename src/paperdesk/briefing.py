"""Bilingual briefing. Every figure is tagged as a demo or a local sample."""

from __future__ import annotations

from paperdesk.cycle import CycleResult


def _money(value: float) -> str:
    return f"{value:,.2f}"


def _pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def _tags(result: CycleResult) -> tuple[str, str]:
    if result.data_label == "demo":
        return "演示", "demo"
    return "本地样本", "local sample"


def render_briefing(result: CycleResult) -> str:
    zh_tag, en_tag = _tags(result)
    accepted = [item for item in result.screens if item.accepted]
    rejected = [item for item in result.screens if not item.accepted]
    lines = [
        "# 纸面交易台简报 / Paper desk briefing",
        "",
        f"- mode: {result.mode}",
        f"- data: {result.data_label}",
        f"- sample_label: {zh_tag} / {en_tag}",
        "",
        "数字来自本地 K 线的纸面复盘，是演示或研究记录，不是实盘盈亏，也不是收益承诺。",
        "Figures come from a paper replay of local bars. They are a demo or a research record, not live profit, and not a promise.",
        "",
        "## 中文",
        "",
        f"数据标记：**{zh_tag}**。模式：**paper（纸面）**。",
        "没有新的 K 线，纸面账本保持不变。" if result.unchanged else "本轮处理了新的决策窗口。",
        "筛选只用决策之前的 K 线。最新观察读到文件里最后一根 K 线，只供阅读，没有参与筛选。",
        "留出段或逐步纸面记账的盈亏来自本地 K 线，不是作者的实盘记录，也不能外推成未来收益。",
        "",
        f"窗口：{result.window_start or '—'} → {result.window_end or '—'}。",
        f"起始纸面资金（{zh_tag}）：{_money(result.starting_cash)}",
        f"期末纸面权益（{zh_tag}）：{_money(result.ending_equity)}",
        f"这段复盘的最大回撤（{zh_tag}）：{_pct(result.max_drawdown)}",
        f"本段纸面成交笔数（{zh_tag}）：{len(result.fills)}",
        f"暂停：{'是' if result.halted else '否'}。账本是否因没有新 K 线而保持原样：{'是' if result.unchanged else '否'}。",
        "",
        "### 市场侦察 / 选择窗口",
        "",
    ]
    if result.scout:
        for note in result.scout:
            lines.append(_scout_line(note, zh_tag, chinese=True))
    else:
        lines.append("这一轮没有新的选择窗口（常见于重复执行同一步）。")
    if result.skipped:
        lines.append("")
        lines.append("未进入研究名单：" + "、".join(result.skipped) + "。")
    lines.extend(["", "### 验证", ""])
    if not result.screens:
        lines.append("没有新的筛选表。")
    else:
        lines.append(f"通过 {len(accepted)} 条，未通过 {len(rejected)} 条。未通过就保持空仓，这是正常结果。")
        lines.append("")
        lines.append(f"| 代码 | 策略 | 结果 | 检查段夏普（{zh_tag}） | 检查段回撤（{zh_tag}） | 说明 |")
        lines.append("| --- | --- | --- | ---: | ---: | --- |")
        for item in result.screens:
            reason = "；".join(reason.zh for reason in item.reasons) if item.reasons else "检查段闸门通过"
            lines.append(
                f"| {item.symbol} | {item.strategy_zh} / {item.strategy} | "
                f"{'通过' if item.accepted else '未通过'} | {item.check.sharpe:.2f} | "
                f"{_pct(item.check.drawdown)} | {reason} |"
            )
    lines.append("")
    if result.unchanged:
        lines.append("本次没有新的筛选。下面如果还有权重，那是账本里已经记下的纸面持仓，不是新的目标。")
    elif result.admissions:
        lines.append("冻结或本步采用的规则：" + "，".join(
            f"{symbol} → {name}" for symbol, name in sorted(result.admissions.items())
        ) + "。")
    else:
        lines.append("本窗口没有规则被采用，纸面目标为空。")
    if result.halt_notes:
        lines.extend(["", "### 风控", ""])
        for note in result.halt_notes:
            lines.append(f"- {note.zh}")
    if result.risk_notes:
        lines.extend(["", "### 其他风控记录", ""])
        for note in result.risk_notes:
            lines.append(f"- {note.zh}")
    lines.extend(
        [
            "",
            "### 期末纸面权重",
            "",
            "下单时单名权重不超过配置上限。下面是按收盘价回看的市值占比（演示或本地样本），价格一动就会离开下单瞬间的数字。",
            "",
        ]
    )
    if result.ending_weights:
        for symbol, weight in sorted(result.ending_weights.items()):
            lines.append(f"- {symbol}: {_pct(weight)}（{zh_tag}）")
    else:
        lines.append("空仓。")
    lines.extend(
        [
            "",
            "## English",
            "",
            f"Data mark: **{en_tag}**. Mode: **paper**.",
            "No new bar. The paper book is unchanged."
            if result.unchanged
            else "This run processed a new decision window.",
            "Admission uses only bars before the decision. The latest scout reads the last bar in the file and does not vote.",
            "Paper gains and losses are a replay of local bars. They are not a live track record and they are not a forecast.",
            "",
            f"Window: {result.window_start or '—'} → {result.window_end or '—'}.",
            f"Starting paper cash ({en_tag}): {_money(result.starting_cash)}",
            f"Ending paper equity ({en_tag}): {_money(result.ending_equity)}",
            f"Max drawdown over this replay ({en_tag}): {_pct(result.max_drawdown)}",
            f"Paper fills in this run ({en_tag}): {len(result.fills)}",
            f"Halted: {'yes' if result.halted else 'no'}. Unchanged because no new bar: {'yes' if result.unchanged else 'no'}.",
            "",
            "### Market scout / selection window",
            "",
        ]
    )
    if result.scout:
        for note in result.scout:
            lines.append(_scout_line(note, en_tag, chinese=False))
    else:
        lines.append("No new selection window on this run.")
    if result.skipped:
        lines.append("")
        lines.append("Left off the research list: " + ", ".join(result.skipped) + ".")
    lines.extend(["", "### Validation", ""])
    if not result.screens:
        lines.append("No new screen table.")
    else:
        lines.append(
            f"{len(accepted)} accepted, {len(rejected)} rejected. A rejection leaves that rule flat. That is a normal result."
        )
        lines.append("")
        lines.append(f"| Symbol | Strategy | Result | Check Sharpe ({en_tag}) | Check drawdown ({en_tag}) | Note |")
        lines.append("| --- | --- | --- | ---: | ---: | --- |")
        for item in result.screens:
            reason = "; ".join(reason.en for reason in item.reasons) if item.reasons else "passed the check-window gates"
            lines.append(
                f"| {item.symbol} | {item.strategy_en} / {item.strategy} | "
                f"{'accepted' if item.accepted else 'rejected'} | {item.check.sharpe:.2f} | "
                f"{_pct(item.check.drawdown)} | {reason} |"
            )
    lines.append("")
    if result.unchanged:
        lines.append(
            "This run did not screen again. Weights below, if any, are positions already in the paper ledger, not a new target."
        )
    elif result.admissions:
        lines.append(
            "Rules used: "
            + ", ".join(f"{symbol} → {name}" for symbol, name in sorted(result.admissions.items()))
            + "."
        )
    else:
        lines.append("No rule was admitted in this window, so the paper target is flat.")
    if result.halt_notes:
        lines.extend(["", "### Risk halt", ""])
        for note in result.halt_notes:
            lines.append(f"- {note.en}")
    if result.risk_notes:
        lines.extend(["", "### Other risk notes", ""])
        for note in result.risk_notes:
            lines.append(f"- {note.en}")
    lines.extend(
        [
            "",
            "### Ending paper weights",
            "",
            "Orders are capped. The list below is marked at the close, so a price change can move a weight off the order-time number.",
            "",
        ]
    )
    if result.ending_weights:
        for symbol, weight in sorted(result.ending_weights.items()):
            lines.append(f"- {symbol}: {_pct(weight)} ({en_tag})")
    else:
        lines.append("Flat.")
    lines.extend(
        [
            "",
            "Next: run `python -m paperdesk tick` and follow only the roles that are due. Do not invent fills that are absent from this briefing.",
            "下一步：运行 `python -m paperdesk tick`，只执行到期的角色。不要编造本简报里没有的成交。",
            "",
        ]
    )
    return "\n".join(lines)


def _scout_line(note, tag: str, *, chinese: bool) -> str:
    vol = "—" if note.realized_vol is None else f"{note.realized_vol * 100:.2f}%"
    trend = "—" if note.trend is None else f"{note.trend * 100:.2f}%"
    if chinese:
        return (
            f"- {note.symbol} 截至 {note.as_of}：日波动 {vol}（{tag}），"
            f"快慢均线差 {trend}（{tag}），评分 {note.score:.2f}。评分不是买卖指令。"
        )
    return (
        f"- {note.symbol} as of {note.as_of}: daily variation {vol} ({tag}), "
        f"fast/slow gap {trend} ({tag}), score {note.score:.2f}. The score is not an order."
    )
