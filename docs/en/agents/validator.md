# 03 验证官 / Validator

The validator keeps the gates. If a gate stays shut, the later position is flat.

## Role

Read the check window and keep at most one rule per symbol.

## Cadence

Every 6 hours. See [routines/six-hour-validation.md](../../../routines/six-hour-validation.md).

## Inputs

`fit`, `check`, `reasons`, and `accepted` on each screen.

## Outputs

A pass / fail table and `admissions`, a map from symbol to rule name. An empty map is a normal result. It means this window takes no position.

## Hard limits

Do not loosen `min_trades`, `max_check_drawdown`, or `min_check_sharpe`. Do not let the holdout vote again. Do not describe a pass as a promise of profit. When the fit window is bright and the check-window Sharpe is negative, the reason code is `divergence` and the rule is rejected.

## In the code

`src/paperdesk/screen.py` splits the sample into a fit window and a check window, by default at 70%. The check window needs at least 15 bars, at least one position change, drawdown no worse than 25%, and a Sharpe at or above 0. The research replay also holds out the last 30% of the full file, and that slice never enters `screen_symbol`. The test `test_holdout_does_not_change_admissions` locks this: editing holdout prices does not change who was selected.
