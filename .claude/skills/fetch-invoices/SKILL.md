---
name: fetch-invoices
description: Login to e-bloc.ro and fetch invoices (facturi) for a given month and association. Use when the user asks to download invoices, fetch facturi, or get bills from e-bloc.ro. Supports multiple associations (my11, my5).
argument-hint: "[my11|my5] [YYYY-MM] [--all|--water]"
disable-model-invocation: true
allowed-tools: Bash, Read, Write, Glob
---

# Fetch Invoices from e-bloc.ro

Fetch invoices from e-bloc.ro for a specific association.

## How to run

```bash
python D:\asociatii\.claude\skills\fetch-invoices\ebloc_fetch.py $ARGUMENTS
```

## Arguments

- **Association**: `my11` (default) or `my5` - which association to fetch for
- **Month**: `YYYY-MM` format (optional, defaults to current month)
- `--water`: Download only water invoices (APA NOVA + TERMOENERGETICA) - this is the default
- `--all`: Download ALL invoices for the month

Arguments can be in any order.

## Associations

| Key | Name | ID | Output dir |
|-----|------|----|------------|
| `my11` | BL. MY11 | 67996 | `my11/<Luna>/` |
| `my5` | BL. MY5 | 128869 | `my5/<Luna>/` |

## Examples

```
/fetch-invoices my11 2026-01        # MY11, January 2026
/fetch-invoices my5 2025-12         # MY5, December 2025
/fetch-invoices my5                 # MY5, current month
/fetch-invoices 2026-01             # MY11 (default), January 2026
/fetch-invoices my5 2025-12 --all   # MY5, all invoices
```

## What it does

1. Reads credentials and association config from `.claude/credentials.json`
2. Logs in to e-bloc.ro (same credentials for both associations)
3. Sets the `asoc-cur` cookie to select the right association
4. Fetches the full invoice list for the specified month
5. By default, downloads only water-related PDFs (APA NOVA + TERMOENERGETICA)
6. Saves to `<association_dir>/<Luna>/` (e.g. `my11/Ianuarie/` or `my5/Decembrie/`)
7. Skips files that already exist locally
8. Outputs JSON with invoice metadata and download results

## After running

Present the user with a summary table of invoices found, highlighting water invoices.
If PDFs were downloaded, confirm the file paths.
