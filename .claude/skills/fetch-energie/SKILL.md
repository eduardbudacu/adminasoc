---
name: fetch-energie
description: Login to e-bloc.ro and download the PPC ENERGIE (electricity) invoice for a given month and association, then analyze it - map consumption points to Scara A / Scara B by address, extract total and per-scara amounts, and split each scara into Lift 75% / Iluminat 25%. Use when the user asks to fetch/download the energy/electricity invoice (factura energie / curent / PPC) or to distribute the electricity bill.
argument-hint: "[my11|my5] [YYYY-MM] [--all]"
disable-model-invocation: true
allowed-tools: Bash, Read, Write, Glob
---

# Fetch & Distribute PPC ENERGIE invoice from e-bloc.ro

The Python script ONLY downloads the PDF (same mechanism as `fetch-invoices`).
**All analysis - reading the PDF, mapping consumption points, extracting amounts,
and the Lift/Iluminat split - is done by the agent (you), not the script.**

## Step 1 - Download the PDF

```bash
python D:\asociatii\.claude\skills\fetch-energie\ebloc_energie.py $ARGUMENTS
```

### Arguments

- **Association**: `my11` (default) or `my5`
- **Month**: `YYYY-MM` format (optional, defaults to current month)
- `--all`: download ALL invoices for the month (default: only PPC ENERGIE)

Arguments can be in any order. The script outputs JSON with `downloaded_files`
(the saved PDF path(s)) and the full invoice list.

### Associations

| Key | Name | ID | Output dir |
|-----|------|----|------------|
| `my11` | BL. MY11 | 67996 | `my11/<Luna>/` |
| `my5` | BL. MY5 | 128869 | `my5/<Luna>/` |

PDFs are saved as `<association_dir>/<Luna>/BlocManagerNET_Doc_<guid>.pdf`.
The script skips files that already exist.

## Step 2 - Read & analyze the PDF (agent does this)

1. **Read the downloaded PDF** (use the `pdf` skill / Read tool on the saved file).
2. **Find the consumption points (locuri de consum)** on **page 2 or 3** of the
   invoice. A PPC ENERGIE invoice for the building has multiple "loc de consum"
   entries, each with an address and a per-point amount.
3. **Map each consumption point to a scara by address**:
   - `BL. MY11 SC. 1` / SC.A address  -> **Scara A**
   - `BL. MY11 SC. 2` / SC.B address  -> **Scara B**
   - Use the `scari` config in `.claude/credentials.json` and the address text on
     the invoice to decide. If an address is ambiguous, ask the user before
     assigning it.
4. **Extract the total amount to pay** (suma totala de plata) from the invoice.
5. **Extract the amount for each scara** (sum of the consumption points mapped to
   that scara).

## Step 3 - Split each scara: Lift 75% / Iluminat 25%

For each scara, split its amount:

```
Lift     = amount_scara * 0.75
Iluminat = amount_scara * 0.25
```

Round each to 2 decimals; if rounding makes the two parts not sum exactly to the
scara amount, put the ±0,01 difference on Lift.

## Step 4 - Present the breakdown table

Show one table:

| Scara | Total Scara | Lift (75%) | Iluminat (25%) |
|---|---|---|---|
| Scara A | ... | ... | ... |
| Scara B | ... | ... | ... |
| **TOTAL** | ... | ... | ... |

- The **TOTAL** row's "Total Scara" must equal the invoice's total amount to pay.
  If it does not, note the discrepancy (e.g. unmapped consumption points or
  building-level charges) and ask the user how to allocate it.
- Below the table, list each consumption point with its address, the scara it was
  mapped to, and its amount, so the mapping is auditable.

## Examples

```
/fetch-energie my11 2026-01      # MY11, January 2026
/fetch-energie my5 2025-12       # MY5, December 2025
/fetch-energie my11              # MY11, current month
/fetch-energie 2026-01           # MY11 (default), January 2026
```
