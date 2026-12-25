# Overnight hardening log

One line per round: screen types, worst problem found, fix, scores after (dev / holdout / old set recall).

- **Round 1** (bank, feed, admin, flight, stocks; 20 imgs): worst = bare numbers ("123343") tagged as address, 35+ false alarms; the model's multi-line address passed the letter check as a whole, then split per line. Fix: pii checks run per OCR line. Round precision 0.72 → 0.89. Guards unchanged: dev 0.96, holdout 0.98, old 1.00 recall.
- **Round 2** (medical, payroll, kanban, crypto, crm; 20 imgs): first fixed my own generator (CRM company column is a person's employer → potentially sensitive, as in profiles). Worst real issue = the model's types with the wrong shape: "$17" as email, "40.73" as IBAN, shortened wallet addresses as passwords. Fix: shape checks for email, IBAN, card, password (password judged on the whole word). Round precision 0.85 → 0.94; round 1 0.89 → 0.91. Guards unchanged.
- **Round 3** (gradebook, hotel, logs, shipping, invoices; 20 imgs): worst = 52 grades ("55", "86") tagged SSN by the model. Fix: SSN shape check, exactly 9 digits. Round precision 0.74 → 0.88. Guards unchanged. Next: regex calls "session:1091ec85020d" cache keys an API key (20 FAs).
