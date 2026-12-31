# Privacy policy and disclaimer

_Last updated: December 30, 2026_

## The short version

Veil runs entirely on your computer. It does not collect, upload or share your screenshots, their text or
anything about you. There is no account, no analytics and no tracking.

Veil can miss things. It is a safety net, not a guarantee. **Always check a screenshot yourself before you
share it.** You are responsible for what you share.

## What Veil reads

When you take a screenshot with one of your chosen shortcuts, Veil reads the image from your clipboard, reads
its text on your computer (Apple Vision on macOS, Tesseract on Windows) and checks it for personal details and
secrets with rules and a small model bundled in the app.

Veil listens for your screenshot shortcuts only. Other keys are ignored and never stored.

## What Veil stores

- **Settings** on your computer: your shortcuts, what to hide, whether onboarding is finished, and counts
  such as how many screenshots were checked. No screenshot content is stored in settings.
- **Redacted copies**, only if you turn on "Keep a copy of redacted screenshots" (saved to Pictures/Veil).
  Originals are never saved.
- **The clipboard:** when you click Done, the redacted image replaces the original on your clipboard.

Nothing is written anywhere else. Opening a link from the app (like "View on GitHub") opens it in your browser.

## The update check

Veil makes one kind of network connection: once a day it asks GitHub (api.github.com) for the list of Veil
releases, to tell you when a new version is out. The request contains no screenshots, text, findings,
settings or identifiers. Like any web request, it shows GitHub your IP address; GitHub's own privacy policy
covers that. Veil never downloads or installs anything itself: clicking the notice opens the release page in
your browser. Turn it off in Settings → "Check for updates".

## What Veil shares

Nothing. Screenshots, their text and findings never leave your computer. The model is bundled in the app and
is never downloaded while the app runs.

## Accuracy and responsibility

Veil detects sensitive information automatically, using text recognition, rules and a machine-learning
model. Automated detection makes mistakes. Veil may:

- miss sensitive information, for example unusual formats, text it reads wrongly, small or low-contrast text,
  handwriting, or information in images;
- cover only part of a value;
- hide things that are not sensitive.

Blur is not a secure way to hide information; use blackout for anything that matters.

**Veil does not guarantee that a screenshot is safe to share.** Check every screenshot before you send,
post or upload it. By using Veil you accept that you are responsible for what you share, and that you use
Veil at your own risk.

Veil is free, open-source software provided under the [MIT license](LICENSE), **"as is", without warranty of
any kind**. To the fullest extent the law allows, the authors and contributors are not liable for any claim,
damages or other loss arising from using Veil, including information Veil did not detect or hide, or
information you shared.

## Changes and contact

Changes to this policy are published in this file, and its history is in the repository. Questions or
concerns: open an issue at https://github.com/getveilapp/veil, or for security problems follow
[SECURITY.md](SECURITY.md).
