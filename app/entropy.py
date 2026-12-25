"""Random-looking tokens: probable secrets even when they match no known key format.

A long token mixing letters and digits with high Shannon entropy ("zX81kQp02LmN7vRt93Bd") is flagged.
UUIDs and bare hex hashes are identifiers, not secrets, and are skipped.
"""
import math
import re
from collections import Counter

from schema import Detection, OCRItem

TOKEN = re.compile(r"[A-Za-z0-9+/_\-.]{16,}={0,2}")
# UUIDs and bare git/MD5/SHA hashes are identifiers. ponytail: a real hex key with no "key="
# or similar before it is skipped too; the regexes catch it when it is labelled.
WORD = re.compile(r"[A-Z]?[a-z]{2,}")  # "handle", "Click": parts of names, not of keys
NOT_SECRET = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}|[0-9a-fA-F]{32}|[0-9a-fA-F]{40}|[0-9a-fA-F]{64}")


LINK = re.compile(r"://|^(?:www\.)?[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}/", re.I)
CREDENTIAL = re.compile(r"(?i)[?&#](?:token|access_token|key|api_key|secret|password|pwd|sig|signature|auth|code)=|://[^/\s:@]+:[^/\s@]+@")


def plain_link(word: str) -> bool:
    """A link whose random path is an ID ("youtu.be/cpPc0Rh9tQa"), not a secret. Links carrying a credential
    ("?token=...", "user:pass@") are not plain; the regexes catch those."""
    return bool(LINK.search(word)) and not CREDENTIAL.search(word)


def shannon_entropy(s: str) -> float:
    counts = Counter(s)
    return -sum(c / len(s) * math.log2(c / len(s)) for c in counts.values())


def looks_random(tok: str) -> float:
    """0..1 score for how much a token looks like a generated secret."""
    t = tok.strip(".=-_")
    if NOT_SECRET.fullmatch(t):
        return 0.0
    if len(t) < 16 or t.count(".") > 2 or re.search(r"\.[A-Za-z]{2,4}$", t):
        return 0.0  # file names, domains, dotted names
    classes = sum([any(c.islower() for c in t), any(c.isupper() for c in t), any(c.isdigit() for c in t)])
    if classes < 2 or not any(c.isdigit() for c in t):  # no digit: hyphenated words, not a key
        return 0.0
    if sum(c.isalpha() for c in t) < len(t) / 2:  # mostly digits: dates, file numbering ("IMG_20261221_1430")
        return 0.0
    words = sum(len(w) for w in WORD.findall(t) if any(v in w.lower() for v in "aeiouy"))
    if words >= len(t) / 2:  # mostly words: code names, file names, words OCR glued together
        return 0.0
    h = shannon_entropy(t)
    if h < 3.5:
        return 0.0
    return min(1.0, 0.55 + 0.1 * (h - 3.5) + 0.01 * (len(t) - 16))


def detect(items: list[OCRItem]) -> list[Detection]:
    out: list[Detection] = []
    for it in items:
        for m in TOKEN.finditer(it["text"]):
            word = re.search(r"\S*\Z", it["text"][:m.start()]).group() + it["text"][m.start():].split()[0]
            s = 0 if plain_link(word) else looks_random(m.group())
            if s > 0:
                out.append(Detection(
                    ocr_id=it["id"], start=m.start(), end=m.end(), category="high_entropy_secret",
                    label="sensitive", score=round(s * it["confidence"], 4), source="entropy",
                ))
    return out
