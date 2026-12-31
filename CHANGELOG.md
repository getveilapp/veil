# Changelog

## Unreleased
- Tells you when a new version is out: once a day Veil asks GitHub for the latest release (nothing about you is sent; turn it off in Settings)
- Same detection scores on Apple silicon, Windows and Linux

## 0.3.0
- Open-sourced as Veil (formerly ScreenGuard), MIT license
- Downloadable apps: macOS .dmg (Apple silicon) and Windows installer, OCR and models bundled
- New Veil look: brand colors, Geist font, logo tray icon
- Choose what Veil hides (names, emails, keys and more) in onboarding and Settings, with single kinds under Advanced
- The screenshot editor sits on frosted glass, like macOS menus
- An image already checked is not checked again when another app (like a dictation tool) puts it back on the clipboard
- Veil stays off until the welcome tour reaches the practice screenshot
- The practice screenshot opens the editor with a short handwritten walkthrough: switch a box, add one, the two buttons
- The editor opens over full-screen apps instead of switching you to the desktop
- Smarter detection: a small on-device transformer replaces spaCy and the line classifier, form labels are paired
  with their values, and macOS uses its built-in Vision OCR. On the new web/chat/form benchmark (held-out
  screenshots) recall rose from 0.70 to 0.98 and fully hidden values from 0.68 to 0.98 at 0.98 precision
- Fewer false alarms on busy screens: on 100 held-back spreadsheets, dashboards, code, terminals and receipts,
  precision rose from 0.54 to 0.92 with recall unchanged at 0.99 (model guesses must have the right shape,
  links aren't passwords, backup-code lists, ALL-CAPS names, chat speakers, small dark text)
- The popup and the "nothing found" message follow you to other Spaces and full-screen apps, and never pull
  you back to the Space where you took the screenshot
- Windows ships as a separate pre-release
- Privacy policy and disclaimer (PRIVACY.md), linked from Settings
- `--scan` for scripts and CI: JSON output, exit 0 clean / 1 found / 2 error
- IP addresses are caught when OCR reads a 0 as `O` or `@`
- Step-by-step setup guide for macOS and Windows
- First-run onboarding: permissions, pick or record your screenshot shortcut, a live practice screenshot, and a tour of what Veil catches
- Menu bar popover on left-click (status, stats, quick actions); right-click for the menu; new Settings window
- Veil listens only for the shortcuts you choose (e.g. ⇧⌘S from a screenshot app)
- Emails are caught when OCR adds a space before the domain ending

## 0.2.0
- Menu bar and tray app that watches the screenshot shortcut
- Redaction editor: cycle visible / blur / blackout, drag, draw
- Boxes snap to measured word positions so no edge of a secret stays readable
- Whole-token redaction for partially matched emails, URLs and keys

## 0.1.0
- On-device OCR with dark-theme inversion and smart upscaling
- Regex detectors for 30+ secret and PII types, Luhn-checked cards
- Two-model NER consensus for names, orgs and places
- ML line classifier plus Shannon-entropy check for random tokens
