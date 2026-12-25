# Overnight hardening log

One line per round: screen types, worst problem found, fix, scores after (dev / holdout / old set recall).

- **Round 1** (bank, feed, admin, flight, stocks; 20 imgs): worst = bare numbers ("123343") tagged as address, 35+ false alarms; the model's multi-line address passed the letter check as a whole, then split per line. Fix: pii checks run per OCR line. Round precision 0.72 → 0.89. Guards unchanged: dev 0.96, holdout 0.98, old 1.00 recall.
