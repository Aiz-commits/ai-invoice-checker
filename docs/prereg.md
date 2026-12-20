# Pre-registration — accuracy test

Written and committed **before any scored run**. The commit time of this file is the proof. If a rule changes later, the change is a new commit, and the report says so.

## What is tested
How often the reader (AI or OCR baseline) extracts a field exactly right, compared with the dataset's own human labels.

## Primary test sets (fixed now)
1. **CORD v2: official `test` (100) + `validation` (100) splits = 200 receipts.** Fields scored: `subtotal` (subtotal.subtotal_price), `tax` (subtotal.tax_price), `total` (total.total_price). A receipt with no label for a field is not scored on that field.
2. **SROIE (rajistics/sroie mirror): all 626 images.** Fields scored: `company`, `date`, `total`.

Nothing is trained or tuned on any of this data. The prompt and regexes are fixed before the first scored run. Changing them after seeing scores makes later numbers "exploratory", labelled as such.

Exploratory only (not headline): CORD train split; RVL-CDIP 50 invoices checked by hand (totals right or wrong).

## Normalisation (both sides, before comparing)
- Amounts: `parse_amount()`, giving a Decimal with 2 decimals. The last `,`/`.` followed by 1–2 final digits is the decimal mark; other `.`/`,`/spaces are thousands separators; currency text is removed.
- Dates: `parse_date()`, giving an ISO date. Day-first for DD/MM/YYYY.
- Names: lower-case, punctuation removed, spaces collapsed.

## Match rules
- Amounts and dates: **exact** after normalisation.
- Company: exact after normalisation (headline), plus a similarity ≥ 0.9 score (difflib ratio) reported separately as secondary.
- A reader failure (`read_ok = False`) counts as wrong on every field and is counted in `read_failed`.

## Metrics
- Per field: % right.
- "All scored fields right": % of documents where every scored field is right.
- Each number is reported for AI and the OCR baseline, with n.
- If the free quota stops a run early, the remaining documents are listed as not run, not dropped silently.

## Known bias (stated before results)
The AI may have seen CORD or SROIE during its training, which could make its scores look better than on new invoices. The RVL-CDIP hand check is a less-contaminated sanity check. Neither set is Moroccan, so the C2 VAT-rate check is not part of accuracy.
