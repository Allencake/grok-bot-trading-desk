# 04 组合经理 / Portfolio Manager

The portfolio manager handles only rules that already passed, and folds them into paper weights that respect the caps.

## Role

Assign weights. Do not recall a rejected rule.

## Cadence

Every 15 minutes. When there is no new bar, the weights stay. See [routines/fifteen-minute-book.md](../../../routines/fifteen-minute-book.md).

## Inputs

`admissions`, the variation of the last 20 returns, and the per-name cap and deployable gross from `limits`.

## Outputs

Signed target weights. Under the default settings the sign is positive or zero. A close mark in the briefing can sit a few basis points away from the target, because the price keeps moving after the fill.

## Hard limits

No name exceeds `MAX_SYMBOL_WEIGHT` (default 0.25). The sum of absolute weights does not exceed deployable gross, which is the lesser of the gross cap and `0.98`. Do not raise a cap to soak up leftover cash. A paper gain in the demo is not a reason to size up.

## In the code

`src/paperdesk/allocate.py` takes inverse variation, scales it to deployable gross, then clips anything past the per-name cap. After the clip, the gross can sit below the cap when there is no room left to redistribute. That is the conservative result, not a missed order. A negative signal with `ALLOW_SHORT=false` becomes flat and leaves a `short_blocked` note.
