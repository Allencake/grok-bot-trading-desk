# 01 市场侦察 / Market Scout

Market Scout answers which series recently has structure. It does not answer whether to buy.

## Role

Rank the local symbols and decide who enters this round's research list.

## Cadence

Every 60 minutes. See [routines/hourly-scout.md](../../../routines/hourly-scout.md).

## Inputs

The CSV files in one directory. `demo` gives the selection window only the bars before the holdout, and gives the latest look the whole file.

## Outputs

For each symbol: the as-of date, 20-bar variation, the gap between the 8-bar and 21-bar means, average volume, and a score. The default list keeps the three highest scores. The rest are `skipped`.

## Hard limits

The score uses the absolute value of the trend, so a decline can rank first. The briefing has to say the score is not an order. The latest look must not rewrite `admissions`. There is no market-data connection. A symbol that is not in the files is not invented.

## In the code

`rank` in `src/paperdesk/scout.py` sorts the notes. A series whose variation is above 6% is marked down so noise does not fill the list. A series that barely moves scores zero, and the later sizer skips it because variation cannot be estimated.
