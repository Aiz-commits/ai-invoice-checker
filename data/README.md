# Data sources (checked 2026-12-20)

All data is real and public. Raw downloads go to `data/raw/` (git-ignored). Nothing here is re-shared unless its license allows it.

| Set | Source | License | Our use |
|---|---|---|---|
| CORD v2 | https://huggingface.co/datasets/naver-clova-ix/cord-v2 · https://github.com/clovaai/cord | **CC BY 4.0** (HF tag + LICENSE-CC-BY in the GitHub repo) | **Main accuracy test.** Small samples may be bundled in the demo, with attribution. |
| SROIE (ICDAR 2019) | HF mirror https://huggingface.co/datasets/rajistics/sroie (626 images, donut-style labels) · official https://rrc.cvc.uab.es/?ch=13 | **Unknown.** The mirror states no license; the official page could not be read (TLS error). | Second accuracy test, **scores only**. Images never bundled or re-shared. Portfolio demo only, never used for a product that is sold. |
| RVL-CDIP, class 11 "invoice" | https://huggingface.co/datasets/jordyvl/rvl_cdip_100_examples_per_class (small copy of aharley/rvl_cdip) | **Unclear** (HF tag "other"; from the Legacy Tobacco Document Library, terms at https://www.industrydocuments.ucsf.edu/help/copyright/) | Exploratory check on 50 invoice pages from an 88 MB public copy, totals read from the images before the AI run. Images never bundled. The full 38.8 GB set is never downloaded. |

Attribution: CORD — Park et al., "CORD: A Consolidated Receipt Dataset for Post-OCR Parsing", NAVER Clova, CC BY 4.0.
