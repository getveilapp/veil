"""A small transformer that tags personal data in text (names, addresses, IDs...), run with ONNX Runtime.

The OCR lines are joined into one document in reading order (build_document), tagged token by token,
and each tagged span is mapped back to the OCR items it covers. Long pages are read in overlapping windows
(WINDOW tokens, OVERLAP shared), ending at a line break where possible, and duplicate predictions from
the overlaps are merged. Models live in models/<name>/ (model*.onnx, tokenizer.json, config.json).
Choose one with VEIL_PII_MODEL; everything runs on-device.
"""
import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

from schema import Detection, OCRItem

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
MODEL = os.environ.get("VEIL_PII_MODEL", "nym")  # Wismut/nym-pii-multilingual-small, MIT
THRESHOLD = float(os.environ.get("VEIL_PII_THRESHOLD", "0.6"))  # tuned on the dev benchmark
WINDOW, OVERLAP = 384, 64
MIN_OCR_CONF = 0.3

S, P = "sensitive", "potentially_sensitive"
NAME = {"PERSON_NAME", "GIVEN_NAME", "SURNAME"}
ADDRESS = {"STREET_ADDRESS", "STREET_NAME", "BUILDING_NUMBER", "SECONDARY_ADDRESS", "CITY", "STATE", "POSTAL_CODE",
           "ZIP_CODE"}
CATEGORY = {  # model entity -> (our category, label); entities not listed are ignored (dates, ages, URLs, usernames...)
    **{t: ("name", S) for t in NAME},
    "EMAIL_ADDRESS": ("email", S), "EMAIL": ("email", S), "PHONE_NUMBER": ("phone", S), "PHONE": ("phone", S),
    "FAX_NUMBER": ("phone", S), "PAYMENT_CARD_NUMBER": ("credit_card", S), "CREDIT_DEBIT_CARD": ("credit_card", S),
    "CVV": ("access_code", S), "PIN": ("access_code", S), "SSN": ("ssn", S), "DATE_OF_BIRTH": ("date_of_birth", S),
    "GOVERNMENT_ID": ("id_number", S), "DRIVER_LICENSE_NUMBER": ("id_number", S), "DRIVERS_LICENSE": ("id_number", S),
    "PASSPORT_NUMBER": ("id_number", S), "PASSPORT": ("id_number", S), "TAX_ID": ("id_number", S),
    "MEDICAL_RECORD_NUMBER": ("id_number", S), "ACCOUNT_NUMBER": ("bank_account", S),
    "ROUTING_NUMBER": ("bank_account", S), "IBAN": ("iban", S), "PASSWORD": ("password", S), "API_KEY": ("api_key", S),
    "COMPANY_NAME": ("organization", P),
}


def build_document(items: list[OCRItem]) -> tuple[str, list[tuple[int, int, OCRItem]]]:
    """Join OCR items in reading order. Returns (text, [(doc_start, doc_end, item)])."""
    if not items:
        return "", []
    rows: list[list[OCRItem]] = []
    for it in sorted(items, key=lambda i: ((i["box"][1] + i["box"][3]) / 2, i["box"][0])):
        cy = (it["box"][1] + it["box"][3]) / 2
        h = max(it["box"][3] - it["box"][1], 1)
        if rows:
            last = rows[-1][0]
            lcy = (last["box"][1] + last["box"][3]) / 2
            if abs(cy - lcy) < 0.5 * h:
                rows[-1].append(it)
                continue
        rows.append([it])

    parts, spans, pos = [], [], 0
    for r, row in enumerate(rows):
        if r:
            parts.append("\n")
            pos += 1
        for k, it in enumerate(sorted(row, key=lambda i: i["box"][0])):
            if k:
                parts.append(" ")
                pos += 1
            parts.append(it["text"])
            spans.append((pos, pos + len(it["text"]), it))
            pos += len(it["text"])
    return "".join(parts), spans


def _to_detections(doc_start, doc_end, category, label, score, spans, source="pii") -> list[Detection]:
    out = []
    for s, e, it in spans:
        lo, hi = max(doc_start, s), min(doc_end, e)
        if lo < hi:
            out.append(Detection(
                ocr_id=it["id"], start=lo - s, end=hi - s, category=category, label=label,
                score=round(score * (0.5 + 0.5 * it["confidence"]), 4), source=source,
            ))
    return out


@lru_cache(maxsize=2)
def _load(name=MODEL):
    import onnxruntime as ort
    from tokenizers import Tokenizer
    d = ROOT / "models" / name
    onnx = next(d.glob("model*.onnx"))
    cfg = json.loads((d / "config.json").read_text())
    labels = ([cfg["id2label"][str(i)] for i in range(len(cfg["id2label"]))] if "id2label" in cfg and
              not (d / "labels.json").exists() else json.loads((d / "labels.json").read_text()))
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 4
    # Apple silicon's KleidiAI int8 kernels round differently ("White" 0.78 there, 0.96 on x86): use the exact
    # kernels so Macs, Windows and CI give the same scores. Ignored on x86.
    opts.add_session_config_entry("mlas.disable_kleidiai", "1")
    session = ort.InferenceSession(str(onnx), opts, providers=["CPUExecutionProvider"])
    tok = Tokenizer.from_file(str(d / "tokenizer.json"))
    if tok.truncation:  # we window long text ourselves
        tok.enable_truncation(10**6)
    if tok.padding:
        tok.no_padding()
    wrap = tok.encode("", add_special_tokens=True).ids  # [CLS, SEP] or the model's equivalent
    return session, tok, labels, wrap[:1], wrap[1:]


def _windows(text, offsets):
    """Token ranges of at most WINDOW tokens, overlapping by OVERLAP, preferring to end at a line break."""
    n, start, out = len(offsets), 0, []
    while start < n:
        end = min(n, start + WINDOW)
        if end < n:
            for k in range(end, end - OVERLAP, -1):  # end just before a token that starts a new line
                if "\n" in text[offsets[k - 1][1]:offsets[k][0]]:
                    end = k
                    break
        out.append((start, end))
        if end == n:
            break
        start = max(end - OVERLAP, start + 1)
    return out


def tag(text: str, name=MODEL) -> list[tuple[int, int, str, float]]:
    """(start, end, entity, score) character spans in text."""
    session, tok, labels, pre, post = _load(name)
    enc = tok.encode(text, add_special_tokens=False)
    ids, offsets = enc.ids, enc.offsets
    if not ids:
        return []
    best = {}  # token index -> (prob, label), keeping the most confident window's view of each token
    for a, b in _windows(text, offsets):
        x = np.array([pre + ids[a:b] + post], dtype=np.int64)
        logits = session.run(None, {"input_ids": x, "attention_mask": np.ones_like(x)})[0][0][len(pre):len(pre) + b - a]
        prob = np.exp(logits - logits.max(-1, keepdims=True))
        prob /= prob.sum(-1, keepdims=True)
        for i, p in enumerate(prob):
            k, j = a + i, int(p.argmax())
            if k not in best or p[j] > best[k][0]:
                best[k] = (float(p[j]), labels[j])
    spans, cur = [], None
    for k in range(len(ids)):
        p, lab = best[k]
        ent = lab[2:] if lab != "O" else None
        s, e = offsets[k]
        if ent and cur and ent == cur[2] and (lab.startswith("I-") or text[cur[1]:s] == ""):
            cur[1], cur[3] = e, cur[3] + [p]  # continues the span (or another piece of the same word)
        else:
            if cur:
                spans.append(cur)
            cur = [s, e, ent, [p]] if ent else None
    if cur:
        spans.append(cur)
    out = []
    for s, e, ent, ps in spans:
        while s < e and text[s].isspace():
            s += 1
        out.append((s, e, ent, float(np.mean(ps))))
    return out


def _join(spans, text):
    """First + last name, and the parts of one address, become one span when only spaces or commas separate them
    (for an address, also a state the model left untagged: "Alimouth, MI 09204")."""
    out = []
    for s, e, ent, p in sorted(spans):
        group = "NAME" if ent in NAME else "ADDRESS" if ent in ADDRESS else None
        gap = text[out[-1][1]:s] if out else ""
        if out and group and out[-1][4] == group and re.fullmatch(r"[ ,]*" + (r"(?:[A-Z]{2}[ ,]*)?" if group == "ADDRESS" else ""), gap):
            last = out[-1]
            out[-1] = [last[0], e, last[2] | {ent}, max(last[3], p), group]
        else:
            out.append([s, e, {ent}, p, group])
    return out


# Types the model over-calls: kept only with a cue on the same line, and never on order/tracking lines.
CUES = {"access_code": re.compile(r"(?i)\b(?:pin|cvv|cvc|security code|passcode|code)\b"),
        "id_number": re.compile(r"(?i)\b(?:id|license|licence|passport|ssn|tax|mrn|medical|member|insurance|dl)\b"),
        "bank_account": re.compile(r"(?i)\b(?:account|acct|a/c|iban|routing|bank|checking|savings|sort code)\b"),
        "date_of_birth": re.compile(r"(?i)\b(?:born|birth|dob|d\.o\.b|birthday|bday)\b")}
NOT_PRIVATE = re.compile(r"(?i)\b(?:tracking|order|invoice|ticket|ref(?:erence)?|sku|item|confirmation)\b")


# What a value of each type must look like. The model labels by context, so on dense screens it calls
# "$17" an email, "40.73" an IBAN and a shortened wallet address "0x9b1e80...296f" a password.
SHAPE = {"email": lambda v: re.search(r"\S@\S+\.\w", v),
         "iban": lambda v: re.match(r"[A-Z]{2}\d{2}[A-Z0-9]{11,}$", v.replace(" ", "")),
         "credit_card": lambda v: 13 <= sum(c.isdigit() for c in v) <= 19,
         "ssn": lambda v: sum(c.isdigit() for c in v) == 9,  # not a grade "86" in a gradebook
         "password": lambda v: not re.search(r"\.\.|…|^[0O]x[0-9a-fA-F]{4}|^[*•●]+$", v)}  # "********": already hidden


# An address has a house number before a street name ("88 Oak Street"), a ZIP or UK postcode, or a street
# word with its number ("Hauptstraße 12"). Not "Union Station 12.3 mi", "494 MB Folder" or "Gate B58".
ADDRESS_SHAPE = re.compile(r"(?:^|\s)\d+[A-Za-z]?\s+[A-Za-z]{3,}|\b\d{5}(?:-\d{4})?\b|\b[A-Z]{1,2}\d[A-Z\d]? ?\d[A-Z]{2}\b"
                     r"|(?:straße|strasse|str\.|weg|gasse|platz)\s*\d|\b(?:rue|via|calle|avenida|street|road|avenue)\b", re.I)


def _line(text, i):
    return text.count("\n", 0, i)


def _keep(cat, s, e, text, name_lines):
    """Context the model can't see on its own. A company or city is private when it's next to a person
    (a signature, a profile), not in an article; a PIN or ID needs a word saying so."""
    span = text[s:e]
    if cat[0] == "address" and not re.search(r"[A-Za-z]{2}", span):
        return False  # a number alone ("8080") is never an address
    if cat[0] == "password" and len(span) < 6:
        return False
    if cat[0] == "password":  # judge the whole word: the model may tag only "fdfd81" of "Oxfdfd81…c025"
        span = re.search(r"\S*\Z", text[:s]).group() + span + re.match(r"\S*", text[e:]).group()
    if cat[0] in SHAPE and not SHAPE[cat[0]](span.strip()):
        return False
    if cat[0] == "phone" and max(sum(c.isdigit() for c in run) for run in re.findall(r"[\d()+\-. ]+", span) or [""]) < 7:
        return False  # 7+ digits in one unbroken run; not "+9", "(171)" or chess moves "2. Bc4 d6 3. Qh5"
    if cat[0] in ("password", "api_key"):
        from entropy import plain_link
        if plain_link(re.search(r"\S*\Z", text[:s]).group() + span + re.match(r"\S*", text[e:]).group()):
            return False
    if cat[0] == "api_key":  # long like a real key, or named as one; not "i-fd100b3aa0d880c77" or "t3.micro"
        word = re.search(r"\S*\Z", text[:s]).group() + span + re.match(r"\S*", text[e:]).group()
        line = text[text.rfind("\n", 0, s) + 1:(text.find("\n", e) + 1 or len(text) + 1) - 1]
        if max(len(w.strip(".,;\"'")) for w in word.split()) < 20 and not re.search(r"(?i)key|token|secret|api|bearer|auth", line):
            return False
    if cat[0] in ("organization", "location"):
        n = _line(text, s)
        return bool(name_lines & {n - 1, n, n + 1})
    if cat[0] in CUES:
        a, b = text.rfind("\n", 0, s) + 1, text.find("\n", e)
        line = text[a:b if b >= 0 else len(text)]
        return bool(CUES[cat[0]].search(line)) and not NOT_PRIVATE.search(line)
    return True


def _recase(text: str) -> str:
    """ALL-CAPS lines (bank statements, labels) in Title Case for the model, which learned names from normal
    text. Same length, so every offset still points at the original."""
    out = []
    for line in text.split("\n"):
        letters = [c for c in line if c.isalpha()]
        t = line.title()
        out.append(t if len(letters) >= 4 and all(c.isupper() for c in letters) and len(t) == len(line) else line)
    return "\n".join(out)


def detect(items: list[OCRItem]) -> list[Detection]:
    text, spans = build_document([it for it in items if it["confidence"] >= MIN_OCR_CONF])
    if not text.strip():
        return []
    found = []
    for s, e, ents, p, group in _join(tag(_recase(text)), _recase(text)):
        if p < THRESHOLD:
            continue
        if group == "ADDRESS":  # a city or state on its own is a place, not an address
            cat = ("address", S) if ents & {"STREET_ADDRESS", "STREET_NAME", "BUILDING_NUMBER", "POSTAL_CODE", "ZIP_CODE"} \
                else ("location", P)
        elif group == "NAME":
            if ents == {"SURNAME"} and text[s - 2:s] == ", " and " " not in text[s:e]:
                continue  # a lone "surname" after a comma is a list item: "Baby Bedroom, White"
            cat = ("name", S)
        else:
            ent = next(iter(ents))
            if ent not in CATEGORY:
                continue
            cat = CATEGORY[ent]
        v = text[s:e]  # digit-free guesses stay: the model sometimes types a name ("Rachel Villa") as a street
        if cat[0] == "address" and any(c.isdigit() for c in v) and not ADDRESS_SHAPE.search(v):
            words = list(re.finditer(r"[A-Z][a-z]+", v))  # "2/18 Sharon Washington" on a kanban card: keep the name
            if len(words) < 2:
                continue
            s, e = s + words[0].start(), s + words[-1].end()
        one_word = len(re.findall(r"[A-Za-z]{3,}", v)) < 2
        if cat[0] == "location" and one_word and "," not in v or \
                cat[0] == "address" and not any(c.isdigit() for c in v) and one_word:
            prev = cat[0] == "address" and re.search(r"(?<![^\s])[A-Z][a-z]+ \Z", text[:s])  # "Mckenzie " before "Garcia"
            first = found and found[-1][2][0] == "name" and " " not in text[found[-1][0]:found[-1][1]]  # not "Amanda Craig"
            if not (first and not text[found[-1][1]:s].strip()) and not prev:
                continue  # one UI word: "Drive", "Beds", "Gate D", a region column "West"
            cat = ("name", S)  # ...but after a first name it is a surname: "Robert" + "Andrews", "Mckenzie" + "Garcia"
            s = prev.start() if prev else s
        found.append((s, e, cat, p))
    name_lines = {_line(text, s) for s, e, cat, p in found if cat[0] == "name"}
    dets = []
    for s, e, cat, p in found:  # checked per OCR line: a block tagged as one address can end in a bare "123343"
        for ps, pe in ((max(s, a), min(e, b)) for a, b, _ in spans if max(s, a) < min(e, b)):
            if _keep(cat, ps, pe, text, name_lines):
                dets += _to_detections(ps, pe, *cat, p, spans, source="pii")
    return dets


if __name__ == "__main__":
    text = "Hi Maria, call Jorge Sullivan at (415) 555-0142.\nHe moved to 242 Christine Glen, Denver, CO 80203 last week."
    for name in [MODEL] if len(sys.argv) < 2 else sys.argv[1:]:
        print(name, [(text[s:e], ent, round(p, 2)) for s, e, ent, p in tag(text, name)])
    long = "\n".join(f"line {i} nothing here" for i in range(400)) + "\nContact Jorge Sullivan today."
    found = [long[s:e] for s, e, ent, p in tag(long) if ent in NAME]
    assert any("Sullivan" in f for f in found), found  # a name past the first window is still found
    print("ok")
