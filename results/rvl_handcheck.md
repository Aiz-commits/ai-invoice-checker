# Page-by-page check on 50 old scanned invoices (RVL-CDIP)

**The AI got 39 of 41 totals right (95.1%).** Exploratory check, not a headline score.

- Pages: the 50 "invoice" pages in the test + validation splits of the public copy `jordyvl/rvl_cdip_100_examples_per_class`
  (the original archive is 38 GB). Many are not clean invoices: cheques, vouchers, quotes, orders, two letters.
- The totals were read from the images by Claude (an AI assistant), not by a person, and committed in
  `results/rvl_hand_labels.json` **before** the Gemini reader saw any page. Anyone can re-check them.
- 41 pages have a clear total and are scored. 5 print no total: the reader left 4 blank and gave a line amount as the
  total on the other. 4 are excluded because the right answer is unclear (cut off, too faint, crossed out).
- Images are never published here (license unclear). Model: gemini-3.5-flash-lite.

## The misses
- **rvl-040**: a credit printed `1,487.89-`. The AI dropped the minus sign, so a credit looks like an amount to pay.
- **rvl-020**: a sideways page. The AI took the goods total (82,078.65) instead of the net payment (1,907.10).
- **rvl-017** (no total printed): the AI gave the first line amount, 179.30, as the total.

## Every scored page

| Page | Read from the image | Gemini | Result |
|---|---|---|---|
| rvl-000 | 1740.00 | 1740.00 | right |
| rvl-002 | 30068.84 | 30068.84 | right |
| rvl-003 | 3750.00 | 3750.00 | right |
| rvl-004 | 1265.00 | 1265.00 | right |
| rvl-005 | 16.20 | 16.20 | right |
| rvl-006 | 9600.00 | 9600.00 | right |
| rvl-007 | 4565.25 | 4565.25 | right |
| rvl-008 | 6000.00 | 6000.00 | right |
| rvl-009 | 731.42 | 731.42 | right |
| rvl-011 | 14.00 | 14.00 | right |
| rvl-012 | 11457.33 | 11457.33 | right |
| rvl-013 | 2295.00 | 2295.00 | right |
| rvl-015 | 221835.06 | 221835.06 | right |
| rvl-016 | 4090.00 | 4090.00 | right |
| rvl-018 | 2117.90 | 2117.90 | right |
| rvl-019 | 2263.40 | 2263.40 | right |
| rvl-020 | 1907.10 | 82078.65 | **wrong** |
| rvl-021 | 1149.13 | 1149.13 | right |
| rvl-022 | 1007.00 | 1007.00 | right |
| rvl-023 | 928.45 | 928.45 | right |
| rvl-025 | 1457.17 | 1457.17 | right |
| rvl-026 | 5450.00 | 5450.00 | right |
| rvl-027 | 33102.63 | 33102.63 | right |
| rvl-028 | 1019.00 | 1019.00 | right |
| rvl-029 | 3750.00 | 3750.00 | right |
| rvl-030 | 59666.09 | 59666.09 | right |
| rvl-031 | 872.48 | 872.48 | right |
| rvl-032 | 226.78 | 226.78 | right |
| rvl-033 | 6648.00 | 6648.00 | right |
| rvl-034 | 16000.00 | 16000.00 | right |
| rvl-035 | 5408.70 | 5408.70 | right |
| rvl-036 | 3750.00 | 3750.00 | right |
| rvl-037 | 3456.00 | 3456.00 | right |
| rvl-038 | 1485810.00 | 1485810.00 | right |
| rvl-039 | 108.00 | 108.00 | right |
| rvl-040 | -1487.89 | 1487.89 | **wrong** |
| rvl-041 | 700.00 | 700.00 | right |
| rvl-043 | 106.02 | 106.02 | right |
| rvl-045 | 15697.03 | 15697.03 | right |
| rvl-046 | 5200.00 | 5200.00 | right |
| rvl-049 | 1350.00 | 1350.00 | right |
