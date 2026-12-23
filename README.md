# Invoice Robot: invoices in, checked Excel out

**Drop in invoices (PDF or photo). An AI copies the amounts, Python checks them, and you download a clean Excel file.**
Built for Moroccan accounting offices (*fiduciaires*). The app is in English and French (choice at the top left).

**Try it:** https://ai-invoice-checker.streamlit.app

## The answer in one minute

How often is a value read **exactly** right? Tested on real public documents, with the rules written and committed before the test ([docs/prereg.md](docs/prereg.md)).

| Test set | Reader | Every field right | Field by field |
|---|---|---|---|
| **CORD**, 200 restaurant receipts | **AI (Gemini)** | **96.9%** | subtotal 97.7 · tax 97.8 · total 99.5 |
| | Basic OCR, after its fix | 16.8% | subtotal 25.0 · tax 20.0 · total 27.5 |
| | Basic OCR, before its fix | 5.6% | subtotal 12.1 · tax 8.9 · total 9.8 |
| **SROIE**, 626 shop receipts | **AI (Gemini)** | **83.9%** | company 88.5 · date 95.8 · total 97.9 |
| | Basic OCR, after its fix | 11.7% | company 26.8 · date 77.5 · total 48.8 |
| | Basic OCR, before its fix | 12.1% | company 32.6 · date 70.8 · total 43.7 |
| **RVL-CDIP**, 41 old scanned invoices (exploratory) | **AI (Gemini)** | n/a | total 95.1 ([page by page](results/rvl_handcheck.md)) |

- **Why two OCR lines?** The first OCR setup was too weak to be a fair comparison: raw photos and missing labels. I fixed it after seeing its scores, so the second result is exploratory and both are shown.
- **Scored per field:** a receipt only counts for the values its label contains. On CORD that is 132 subtotals, 90 taxes and 193 totals.
- **Company names are the weak spot.** A name must match the label exactly. With a "nearly the same" rule (90% similar), the AI gets 92.2% on SROIE.

## How it works

1. **Read:** Gemini copies what is printed: supplier, number, date, amount before tax, tax, total. It is told never to calculate.
2. **Check:** plain Python rules decide, each one with tests.
3. **Export:** Excel with three sheets: *Résumé* (opens first: counts, totals, what to review), *Factures*, *Alertes*.

| Rule | What it checks | Level |
|---|---|---|
| C1 | Amount before tax + tax = total (tolerance 0.1%) | error, or to check when an amount is missing |
| C2 | Moroccan VAT rate valid on the invoice date (20% or 10% since 2026) | to check |
| C3 | Same file twice, or same supplier with the same number (or same date and total) | error |
| C4 | Missing supplier, date or total | to check |
| C5 | Date in the future, or older than 2 years | to check |
| C6 | Reading failed, or an amount is not in the document's text | to check |

## Private mode: the invoices stay on your computer

Accounting files are confidential, so the app can also read them with an AI that runs **on your own computer**, instead of Google's.

1. Install [Magnitude](https://github.com/magnitudedev/magnitude) (free) and download the model **Qwen3.5 4B** (about 4 GB).
2. Do the steps in *Run it yourself* below. No Gemini key is needed.
3. On Windows, double-click `start_private.cmd`. On Mac/Linux: `PRIVATE_ONLY=1 .venv/bin/python -m streamlit run app/Home.py --server.address 127.0.0.1`

- **Google is never offered** when the app is started this way. If the local AI stops, the app shows an error; it never switches to an online service.
- **The invoice can only go to this computer:** any other address is refused, proxies are ignored and redirects are not followed ([code](invoice_robot/reader/local.py), [tests](tests/test_reader_local.py)).
- **Not on the online demo:** it runs on a public server, so private mode only exists on your own computer.
- **It is weaker than Gemini.** On 200 random SROIE receipts, company, date and total were all exactly right on **77.5%** (Gemini on the same 200: 84.5%). Total alone: 94.5% against 97.0%. The rules were fixed before the run, and unreadable receipts count as wrong.
- **Known weak spots:** it sometimes takes the wrong total (a subtotal, the cash given, or tax added twice) or misreads the year. The checks flag many of these mistakes, not all, so a person must still look.
- Tested on one Windows PC with a 6 GB graphics card (RTX 3060) and 16 GB of memory: about 10 seconds per receipt.

## Honest limits

- **Not tested on Moroccan invoices.** The receipts are from Indonesia and Malaysia, the old invoices mostly from the US and Belgium.
- **The scores may be flattering.** Gemini may have seen these public sets during its training.
- **Credit notes are risky.** Gemini read a credit printed `1,487.89-` as a positive amount, and the basic OCR mode always drops minus signs.
- **Privacy:** in AI (Gemini) mode, each image is sent to Google. On the free plan, Google may use it to improve its products. Don't send confidential invoices without written permission.
- **The published scores are slightly strict.** Some labels are in a form the parser could not read during the test (21 SROIE dates like `28 MAR 18`, 2 CORD taxes printed `-`), so they count as wrong. The parser was improved after the test, but the scores were not recalculated.
- A cash invoice with stamp duty (*droit de timbre*) triggers C1 even when it is correct.
- Only page 1 of a PDF is read (the app says so). No line items.
- An invoice that mixes 20% and 10% VAT is flagged even when it is correct.
- The VAT rates come from [an accounting firm's summary](https://upsilon-consulting.com/reforme-tva-maroc-2024-2026/), not from the tax office's own text.
- A person still checks the alerts. This does not replace an accountant.

## Data

| Set | License | What is published here |
|---|---|---|
| [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) (Park et al., NAVER Clova) | CC BY 4.0 | scores, and the AI's answers for 3 receipts (used in tests) |
| [SROIE mirror](https://huggingface.co/datasets/rajistics/sroie) | not stated | scores only |
| [RVL-CDIP sample](https://huggingface.co/datasets/jordyvl/rvl_cdip_100_examples_per_class) | unclear | scores and the 41 totals, no images |

More detail: [data/README.md](data/README.md).

## Run it yourself

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt    # Windows; use .venv/bin/python on Mac/Linux
cp .env.example .env                                       # then paste your free Gemini key into .env
.venv/Scripts/python -m streamlit run app/Home.py
.venv/Scripts/python -m pytest -q
.venv/Scripts/python scripts/run_eval.py --set cord --reader ai    # downloads the data, uses your free quota
```

The basic OCR reader also needs [Tesseract](https://github.com/tesseract-ocr/tesseract) installed.

## En français

Déposez vos factures (PDF ou photo) : l'IA recopie les montants, Python vérifie les calculs, le taux de TVA marocain, les doublons et les champs manquants, puis vous téléchargez un Excel propre. Sur 200 reçus publics réels, l'IA lit tous les montants à vérifier exactement justes dans 96,9 % des cas. L'outil n'a pas encore été testé sur des factures marocaines, et un humain valide toujours les alertes.

**Mode privé :** l'application peut aussi lire les factures avec une IA installée sur votre ordinateur (Magnitude), sans les envoyer à Google. Lancez `start_private.cmd`. Elle est moins précise que Gemini : fournisseur, date et total tous justes sur 77,5 % de 200 reçus pris au hasard (Gemini sur les mêmes : 84,5 %).

---

Built by a BBA student (Data Analytics & AI + FinTech) as portfolio project #3, after
[AI Forensic Red-Flag Detector](https://github.com/Aiz-commits/ai-forensic-red-flag-detector) and
[Earnings Call Tone](https://earnings-call-tone.streamlit.app).
