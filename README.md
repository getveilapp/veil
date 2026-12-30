<p align="center">
  <img src="brand/logo-mark.svg" width="72" alt="Veil logo">
</p>

<h1 align="center">Veil</h1>

<p align="center">
  <b>Screenshots that hide your secrets.</b><br>
  Veil checks every screenshot the moment you take it, finds API keys, passwords, card numbers and personal data,
  and blacks them out before you paste. Everything runs on your machine.
</p>

<p align="center">
  <a href="https://github.com/kumarshaswat/veil/actions/workflows/ci.yml"><img src="https://github.com/kumarshaswat/veil/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/kumarshaswat/veil/releases/latest"><img src="https://img.shields.io/github/v/release/kumarshaswat/veil?include_prereleases" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/platform-macOS%20%7C%20Windows-lightgrey.svg" alt="macOS and Windows">
  <img src="https://img.shields.io/badge/python-3.12-blue.svg" alt="Python 3.12">
</p>

---

```
screenshot → OCR → regex + form fields + PII model → merge → editor (only if something is found) → redacted copy
```

## Why

A screenshot pasted into Slack, a GitHub issue or a support ticket is one of the easiest ways to leak a key.
Most redaction tools upload your image to find what to hide, which is the leak you were trying to prevent.
Veil never sends your pixels anywhere.

## Features

- **100% on-device.** OCR, detection and redaction run locally. The original image stays in memory only.
- **30+ detectors.** Provider keys (AWS, GitHub, Slack, Stripe, Google, OpenAI), JWTs, private keys, connection
  strings, passwords, emails, phones, SSNs, Luhn-checked cards, IBANs, bank numbers, IDs, IPs, names, addresses and more.
- **Layered detection.** Regex rules for keys and structured data, form labels paired with their values by
  layout, a small on-device transformer for names, addresses and IDs, and an entropy check for random-looking tokens.
- **Quiet by default.** Clean screenshots get a short toast. The editor only opens when something is found.
- **Blackout first.** Every finding starts blacked out. Blur is offered but marked as not secure.
- **Fast.** About 0.2 s for small captures, 2–3 s for a full Retina window.

## Download

| Platform | Where | File | Requires |
|---|---|---|---|
| macOS | [Latest release](https://github.com/kumarshaswat/veil/releases/latest) | `Veil-<version>-macos-arm64.dmg` | macOS 15+, Apple silicon |
| Windows (pre-release) | [Releases](https://github.com/kumarshaswat/veil/releases), tagged `-windows` | `Veil-<version>-windows-x64-setup.exe` | Windows 10 or 11, x64 |

The Windows build passes the same automated checks but has had less hands-on testing, so it ships as a
pre-release for now.

OCR and language models are bundled, so there's nothing else to install.

> **Builds aren't code-signed yet.** The first time you open Veil:
> - **macOS:** if it's blocked, open System Settings → Privacy & Security and click **Open Anyway**
>   (or run `xattr -dr com.apple.quarantine /Applications/Veil.app`).
> - **Windows:** if SmartScreen appears, click **More info → Run anyway**.
>
> Every release lists SHA-256 checksums in `SHA256SUMS.txt`.

## Run from source

Requires Python 3.12 and [Tesseract](https://github.com/tesseract-ocr/tesseract).

```bash
# macOS: brew install tesseract   ·   Windows: https://github.com/UB-Mannheim/tesseract/wiki
git clone https://github.com/kumarshaswat/veil.git
cd veil/app
python3.12 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python ../packaging/fetch_models.py   # the PII model, about 120 MB, pinned and checksummed
python app.py
```

## Using it

The Veil icon appears in the menu bar or system tray. Take a screenshot to the clipboard
(macOS: <kbd>Cmd</kbd>+<kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>4</kbd>, Windows: <kbd>Win</kbd>+<kbd>Shift</kbd>+<kbd>S</kbd>).
If anything sensitive is found, the editor opens:

- Click a box to cycle **visible → blur → blackout**. Hover to see what it is.
- Drag a box to move it, or drag on empty space to add your own.
- **Done** (<kbd>Enter</kbd>) puts the redacted PNG on the clipboard. **Keep original** (<kbd>Esc</kbd>) closes without changes.

On macOS, allow **Input Monitoring** for Veil when asked, so it can see the screenshot shortcut.

Scan images from a script or CI with `Veil --scan image.png` (or `python app.py --scan image.png`). It prints JSON and exits
with 0 if nothing was found, 1 if something was, and 2 on error.

Full setup notes (macOS permissions, Windows paths, EasyOCR) are in [`app/README.md`](app/README.md).

## Accuracy

macOS (Vision OCR), on synthetic screenshots filled with fake data. "Found" means at least half of a value is
covered; "fully hidden" means at least 90%.

| Set | Precision | Found (recall) | Fully hidden |
|---|---|---|---|
| Held-out chats, email, web pages and forms (30 screenshots, never tuned on) | 0.99 | 0.99 | 0.99 |
| Sealed dense screens: spreadsheets, dashboards, code, terminals, receipts (100, never tuned on) | 0.92 | 0.99 | 0.98 |

These are synthetic, so they say how well Veil handles layouts like these, not how it does on your screen.
Real-screenshot results are the next item on the roadmap; details in [app/results/](app/results/).

## Repository layout

```
app/        Python engine and desktop app (OCR, detectors, merge, redaction, tray app, evaluation)
packaging/  PyInstaller spec, macOS .dmg and Windows installer scripts
brand/      Logo and brand notes
docs/       Feature ideas
```

## Roadmap

- Real-world screenshot benchmark with a locked test split
- Many more provider key formats (gitleaks-style rule set)
- International phone numbers, webhook URLs, handles, health data
- Custom rules and word lists
- Code-signed and notarized builds
- Linux support and a browser extension

See [`docs/feature-ideas.md`](docs/feature-ideas.md) for more.

## Contributing

Bug reports, missed detections and new detectors are all welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first.
**Never include real secrets or personal data** in issues, test images or pull requests.

## Credits

Veil started as ScreenGuard, a university AI + Cybersecurity course project built by Shaz (desktop app and
pipeline), Huy (OCR and redaction), Mohammad (regex detection and classifier) and Sahas (NER, merging,
evaluation and the dataset).

Names, addresses and other personal details are found by
[nym-pii-multilingual-small](https://huggingface.co/Wismut/nym-pii-multilingual-small) (MIT), bundled in the
app. Other bundled software is listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Privacy

Veil runs entirely on your computer and collects nothing. It can miss things: always check a screenshot
before you share it. Full policy and disclaimer: [PRIVACY.md](PRIVACY.md).

## License

[MIT](LICENSE)
