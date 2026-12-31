<div align="center">

<img src="brand/logo-mark.svg" width="72" height="72" alt="">

# Veil

**Screenshots that hide your secrets.**<br>
Veil checks every screenshot the moment you take it, finds keys, passwords, card numbers and personal details,
and blacks them out before you paste. Everything runs on your computer.

[![Latest release](https://img.shields.io/github/v/release/getveilapp/veil?label=release&color=5359bb&labelColor=202129&style=flat-square)](https://github.com/getveilapp/veil/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-5359bb?labelColor=202129&style=flat-square)](LICENSE)
[![macOS 15+ · Windows](https://img.shields.io/badge/macOS_15+_·_Windows-5359bb?labelColor=202129&style=flat-square)](#download)
[![Tests](https://img.shields.io/github/actions/workflow/status/getveilapp/veil/ci.yml?branch=main&label=tests&color=5359bb&labelColor=202129&style=flat-square)](https://github.com/getveilapp/veil/actions/workflows/ci.yml)

[**Website**](https://getveilapp.vercel.app) &nbsp;·&nbsp; [**Download**](#download) &nbsp;·&nbsp; [How it works](#how-it-works) &nbsp;·&nbsp; [Features](#features) &nbsp;·&nbsp; [What it catches](#what-it-catches) &nbsp;·&nbsp; [Privacy](#privacy) &nbsp;·&nbsp; [Releases](https://github.com/getveilapp/veil/releases)

<br>

<img src="docs/readme/hero.png" alt="Veil's editor over a team chat screenshot: 13 sensitive items, including an AWS key, a database URL, a password, names, an email, a phone and a card number, are blacked out. The menu bar popover shows 184 screenshots checked and 41 secrets caught." width="100%">

</div>

<br>

## Download

<a href="https://github.com/getveilapp/veil/releases/latest"><img src="docs/readme/download-macos.svg" alt="Download for macOS" height="58"></a>
&nbsp;
<a href="https://github.com/getveilapp/veil/releases"><img src="docs/readme/download-windows.svg" alt="Windows pre-release" height="58"></a><br>
<sub>Free and open source · OCR and the detection model are bundled, nothing else to install · checksums in `SHA256SUMS.txt` on every release</sub>

1. **Install.** On macOS, open the `.dmg` and drag Veil to Applications. On Windows, run the `-setup.exe`.
2. **Take the welcome tour.** It asks for one permission, learns your screenshot shortcut, and lets you
   practice on a fake card. About a minute.
3. **Take screenshots as usual.** Veil sits in the menu bar or system tray and checks each one.

> [!NOTE]
> **The apps aren't code-signed yet**, so the first open needs one extra click.
> **macOS:** if Veil is blocked, open System Settings › Privacy & Security and click **Open Anyway**.
> **Windows:** if SmartScreen appears, click **More info › Run anyway**.
> The Windows build passes the same automated checks but has had less hands-on testing, so it ships as a
> separate pre-release for now.

<br>

## How it works

<img src="docs/readme/before-after.png" alt="The same chat screenshot before and after Veil: the AWS key, database URL, password, names, email, phone, card number and expiry are blacked out; the rest of the conversation stays readable" width="100%">

A screenshot pasted into Slack, a GitHub issue or a support ticket is one of the easiest ways to leak a key.
Most redaction tools upload the image to find what to hide, which is the leak you were trying to prevent.
Veil reads the screenshot on your computer and never sends it anywhere.

1. **Read.** When you press your screenshot shortcut, Veil reads the text in the image: Apple Vision on macOS,
   Tesseract on Windows.
2. **Find.** Rules for keys and structured data, form labels paired with their values, a small on-device model
   for names and addresses, and a randomness check for tokens.
3. **Hide.** If something is found, the editor opens with every finding blacked out. **Done** puts the redacted
   copy on your clipboard, so you paste the safe one.

About 0.2–0.3 s per screenshot on Apple silicon. Clean screenshots get a short "No sensitive information
found" and nothing else.

<br>

## Features

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/readme/feature-editor.png" alt="Three boxes in the editor: one dashed and visible, one blurred, one blacked out"><br>
<b>Every box is yours to change</b><br>
<sub>Click a box to cycle visible, blur and blackout. Drag to move it, or drag anywhere to cover something Veil missed. Blackout is the default, because blur can sometimes be undone.</sub>
</td>
<td width="50%" valign="top">
<img src="docs/readme/feature-menubar.png" alt="Veil's menu bar popover: protecting your screenshots, listening for three shortcuts, 184 screenshots checked, 41 secrets caught"><br>
<b>Lives in your menu bar</b><br>
<sub>See what it's listening for and what it has caught, pause it with one switch, or check what's on the clipboard right now.</sub>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="docs/readme/feature-toast.png" alt="A small dark toast: No sensitive information found"><br>
<b>Quiet when there's nothing to hide</b><br>
<sub>No window, no click. A clean screenshot gets a short toast and stays on your clipboard as it was.</sub>
</td>
<td width="50%" valign="top">
<img src="docs/readme/feature-kinds.png" alt="Settings, What to hide: switches for names, emails, phone numbers, addresses, passwords and keys, cards and banking, ID numbers, and other"><br>
<b>You choose what counts</b><br>
<sub>Everything is hidden by default. Happy to share names or company names? Switch them off, or pick single kinds like IBANs or JWTs under Advanced.</sub>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="docs/readme/feature-practice.png" alt="Welcome tour: take a screenshot of this card, a fake .env file with an AWS key, a password and an email"><br>
<b>Practice on a fake card</b><br>
<sub>The welcome tour has you screenshot a card of fake secrets and walks you through the editor, so the first real catch isn't a surprise.</sub>
</td>
<td width="50%" valign="top">
<img src="docs/readme/feature-catches.png" alt="Welcome tour: it catches what you'd miss, with blacked-out examples of API keys, passwords in chat, card numbers, names, emails and phones"><br>
<b>Works on any screen</b><br>
<sub>Terminals, code, chats, email, forms, spreadsheets and dashboards, in light or dark mode, on Retina or not.</sub>
</td>
</tr>
</table>

<br>

## What it catches

| Kind | Examples |
|---|---|
| **Passwords and keys** | AWS, GitHub, Slack and other provider keys, JWTs, bearer and access tokens, private keys, database URLs, passwords, PINs, recovery phrases, random-looking secrets |
| **Cards and banking** | Card numbers (Luhn-checked) and expiry dates, IBANs, bank account numbers, salaries |
| **Personal details** | Names, emails, phone numbers, street addresses, cities |
| **ID numbers** | Social Security numbers, passport and license numbers, dates of birth |
| **Other** | Company names, IP addresses |

Each kind can be switched off in Settings. Veil can miss things: **always look at a screenshot before you share it.**

<details>
<summary><b>How accurate is it?</b></summary>
<br>

Measured on macOS (Vision OCR) on synthetic screenshots filled with fake data. "Found" means at least half of
a value is covered; "fully hidden" means at least 90%.

| Set | Precision | Found (recall) | Fully hidden |
|---|---|---|---|
| Held-out chats, email, web pages and forms (30 screenshots, never tuned on) | 0.99 | 0.99 | 0.99 |
| Dense screens: spreadsheets, dashboards, code, terminals, receipts (100, never tuned on) | 0.92 | 0.99 | 0.98 |

These are synthetic, so they say how well Veil handles layouts like these, not how it does on your screen.
A real-screenshot benchmark is next on the roadmap. Details in [`app/results/`](app/results/).

</details>

<br>

## Privacy

- **Nothing leaves your computer.** Screenshots, their text and what Veil found are never uploaded. The
  model is bundled, never downloaded. The only network request is a daily update check that asks GitHub for
  the latest version number and sends nothing about you (you can turn it off in Settings).
- **No account, no analytics, no tracking.**
- **It listens for your screenshot shortcuts only.** Other keys are ignored and never stored.
- **Originals are never saved.** Redacted copies are saved only if you turn that on.

[Full policy and disclaimer](https://getveilapp.vercel.app/privacy)

<details>
<summary><b>Permissions, and why</b></summary>
<br>

| Permission | What it's for | What it does **not** do |
|---|---|---|
| **Input Monitoring** (macOS) | Noticing when you press one of your screenshot shortcuts | Read, store or send any other key |
| **Clipboard** (no prompt) | Reading the screenshot you just took, and putting the redacted copy back | Read anything that isn't an image, or keep the original |

Windows needs no permissions. Veil doesn't need Screen Recording: it only sees the screenshots you take.

</details>

<br>

## Use it from scripts

```sh
/Applications/Veil.app/Contents/MacOS/Veil --scan screenshot.png   # the installed app on macOS
python app/app.py --scan screenshot.png                            # from source
```

Prints the findings as JSON and exits with `0` if nothing was found, `1` if something was, and `2` on error,
so it can gate a CI step that uploads screenshots.

<br>

## Build from source

<details>
<summary><b>Running and building it yourself</b></summary>
<br>

Requires Python 3.12, and [Tesseract](https://github.com/tesseract-ocr/tesseract) on Windows.

```sh
git clone https://github.com/getveilapp/veil.git
cd veil/app
python3.12 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python ../packaging/fetch_models.py   # the PII model, about 120 MB, pinned and checksummed
python app.py
```

Tests: `python test_detect.py`, `python test_app.py`, `python test_ui.py`. Packaging (PyInstaller, the `.dmg`
and the Windows installer) is in [`packaging/`](packaging), and releases are built by
[`.github/workflows/release.yml`](.github/workflows/release.yml). The README images are made from the real
app with `python packaging/make_readme_images.py`.

Full setup notes (macOS permissions, Windows paths) are in [`app/README.md`](app/README.md).

```
app/        engine and desktop app: OCR, detectors, merge, redaction, tray app, evaluation
packaging/  PyInstaller spec, .dmg and Windows installer scripts, README images
brand/      logo and brand notes
docs/       feature ideas, README images
```

</details>

<br>

## Roadmap

- A real-world screenshot benchmark
- More provider key formats (gitleaks-style rules), international phone numbers, webhook URLs, health data
- Custom rules and word lists
- Code-signed and notarized builds
- Linux and a browser extension

More in [`docs/feature-ideas.md`](docs/feature-ideas.md).

## Contributing

Missed detections, false alarms and new detectors are all welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
**Never include real secrets or personal data** in issues, test images or pull requests. Security problems:
[SECURITY.md](SECURITY.md).

## Credits

Veil started as ScreenGuard, a university AI + Cybersecurity course project by Shaz (desktop app and
pipeline), Huy (OCR and redaction), Mohammad (regex detection and classifier) and Sahas (NER, merging,
evaluation and the dataset).

Names, addresses and other personal details are found by
[nym-pii-multilingual-small](https://huggingface.co/Wismut/nym-pii-multilingual-small) (MIT), bundled in the
app. Other bundled software is listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

[MIT](LICENSE). Veil is provided as is: it can miss things, so check what you share.
