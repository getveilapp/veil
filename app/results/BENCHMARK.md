# Detection benchmark

72 screenshots of chats, email, inboxes, account and checkout forms, profiles, order pages, support tickets
and news articles, all with fake data (`data/make_web.py`). Ground truth is the exact ink of every value
the labelling policy says to hide. **Dev** (42 images) was used for tuning. **Holdout** (30 images: two
layouts never tuned on, plus one data seed of every other layout) is only reported.

Found = at least half of a value covered. Fully hidden = at least 90% covered (nothing readable left).
Precision = share of boxes that land on something sensitive.

## Before and after (same benchmark, same ground truth)

| | OCR | Found | Fully hidden | Precision |
|---|---|---|---|---|
| Dev, v0.2 pipeline (regex + spaCy NER + line classifier) | Tesseract | 0.59 | 0.58 | 0.83 |
| **Dev, now** (regex + form fields + PII model + entropy) | Vision | **0.96** | **0.95** | **1.00** |
| Holdout, v0.2 pipeline | Tesseract | 0.70 | 0.68 | 0.94 |
| **Holdout, now** | Vision | **0.98** | **0.98** | **0.98** |
| Holdout, now (Windows path) | Tesseract | 0.97 | 0.96 | 0.97 |

The old 15-screenshot set (code, terminals, .env files) stays at 1.00 found. Speed: 0.14 s per screenshot
(0.12 s OCR, 0.01 s PII model) on Apple silicon, down from about 0.18 s.

## What each step did (holdout, found / fully hidden)

1. Apple Vision OCR instead of Tesseract on macOS: chat names stopped being glued to timestamps.
2. Form-field pairing (`fields.py`): "Expiry" + "05/27" in separate boxes is a card expiry.
3. A small transformer (`pii_model.py`, int8 ONNX, MIT) replaced spaCy and the line classifier: names with no
   cue (inbox senders, signatures), addresses with unusual street names, IDs.
4. Context rules and a 0.6 cut-off tuned on dev: companies and cities only next to a person, PINs, IDs and
   birthdays need a cue, a number alone is never an address.

Run: `python evaluate.py --data data/web/holdout --out results/web_holdout` (failures in `failures_*.md`).

## Known gaps

- Synthetic pages are cleaner than real ones: check against your own screenshots in `data/mine/` (gitignored).
- A few chat sender names are still missed (about 1 in 20 in chats), mostly where the name is also a common word.
- Usernames and @handles are not covered yet.
