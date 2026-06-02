---
name: fetch-index
description: Login to e-bloc.ro and fetch the meter index (index contoare) for a given month and association, then compute per-apartment consumption and totals per staircase (scara). Use when the user asks to pull meter readings, index apometre/contoare, or compute consumption totals per scara. Supports multiple associations (my11, my5).
argument-hint: "[my11|my5] [YYYY-MM]"
disable-model-invocation: true
allowed-tools: Bash, Read, Write, Glob
---

# Fetch Meter Index from e-bloc.ro

Fetch meter readings (index contoare) for a specific association and month, and
compute consumption totals grouped by staircase (scara).

## How to run

```bash
python D:\asociatii\.claude\skills\fetch-index\ebloc_index.py $ARGUMENTS
```

## Arguments

- **Association**: `my11` (default) or `my5` - which association to fetch for
- **Month**: `YYYY-MM` format (optional, defaults to current month)

Arguments can be in any order.

## Associations & staircases

Staircase ranges (by apartment number) are configured per association in
`.claude/credentials.json` under each association's `scari` key.

| Key | Name | ID | Staircases (apartment numbers) |
|-----|------|----|--------------------------------|
| `my11` | BL. MY11 | 67996 | Scara A (1–27), Scara B (28–63) |
| `my5` | BL. MY5 | 128869 | single staircase (1–25) |

## Examples

```
/fetch-index my11 2026-04        # MY11, April 2026
/fetch-index my5 2026-03         # MY5, March 2026
/fetch-index my5                 # MY5, current month
/fetch-index 2026-04             # MY11 (default), April 2026
```

## What it does

1. Reads credentials and association config (including `scari`) from `.claude/credentials.json`
2. Logs in to e-bloc.ro and selects the association via the `asoc-cur` cookie
3. POSTs to `AjaxGetIndexContoare.php` with `pIdAsoc`, `pLuna`, `pIdAp=-1`
4. Parses meter records (`tip 1` = AR cold water, `tip 2` = ACM hot water)
5. Computes consumption per meter in mc = `(index_nou - index_vechi) / 1000` (indexes are in liters)
6. Assigns apartment numbers by ascending `id_ap` (Nth apartment = `Ap. N`), then
   groups apartments into staircases using the configured `scari` ranges
7. Sums AR and ACM consumption per staircase and for the whole association
8. Outputs JSON with per-apartment detail, per-staircase totals, and grand total

## Data notes

- Indexes are stored in **liters**; consumption is `(index_nou - index_vechi) / 1000` mc
- Meters whose readings are not yet entered for the month have empty index values;
  these are excluded from totals and counted in `necitite` (unread)
- `tip 1` = **AR** (apa rece / cold), `tip 2` = **ACM** (apa calda menajera / hot)
- The blank header row (`id_ap=0`, `tip=0`) is filtered out

## After running

Present the user with a per-staircase totals table (Scara | Apartamente | AR mc | ACM mc),
plus the association total. If any meters are unread (`necitite` > 0), call that out —
the totals are partial for that month.
