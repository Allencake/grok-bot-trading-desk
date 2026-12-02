# 05 风控官 / Risk Officer

The risk officer can still veto a weight after the portfolio manager has sized it.

## Role

Apply the caps, the day's loss, the drawdown halt, and the kill switch.

## Cadence

Every 15 minutes, and before every fill inside `step` or `demo`. See [routines/fifteen-minute-book.md](../../../routines/fifteen-minute-book.md) and [routines/kill-switch.md](../../../routines/kill-switch.md).

## Inputs

The target weights, current paper equity, peak equity, equity at the start of the session, and `KILL_SWITCH`.

## Outputs

The weights that may be filled, or flat. A flatten carries a reason code: `kill_switch`, `max_drawdown`, or `daily_loss`.

## Hard limits

Do not loosen a percentage in `.env`. Do not set `KILL_SWITCH` back to false on your own. There is no action that reduces a real position. If `TRADING_MODE` is not `paper`, the process exits.

## In the code

`review_targets` in `src/paperdesk/risk.py` clips, blocks shorts, and honors the kill switch before a fill. `breach_reason` checks drawdown and the day's loss at the close. On a breach the book is flattened at that close, and later bars add no new risk. With the kill switch on, the `demo` fill list is empty.
