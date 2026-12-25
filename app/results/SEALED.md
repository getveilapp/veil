# Sealed dense-screen set

100 screenshots (50 pages x light 2x / dark 1x): spreadsheets, dashboards, sports, code, terminal,
calendar, receipts (`data/make_dense.py sealed`). Scored once before the overnight run and once after.
Its failures are never opened, and overnight rounds use other screen types, so a change in this score
means the fixes generalise.

| When | Commit | Precision | Recall | Fully hidden | FP rate (lines) |
|---|---|---|---|---|---|
| Before (2026-12-24) | db63914+ | 0.54 | 0.99 | 0.98 | 0.210 |
| After 14 rounds (2026-12-24) | 04a283b | **0.92** | 0.99 | 0.98 | 0.012 |
