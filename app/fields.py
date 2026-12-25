"""Form fields: a value is sensitive because of the label next to it.

Web forms and profile pages put "Expiry" and "05/27" in separate boxes, so no detector sees them
together. This pairs each label with its value box, by layout:
- to its right on the same row (they overlap vertically), at most 8 line heights away, or
- directly below it (they overlap horizontally), at most 1.5 line heights down,
and takes the nearest. The label decides the category and the value must look like one ("05/27" for an
expiry, two capitalised words for a name), so an empty field can't borrow its neighbour's label and a
heading isn't redacted. Only the value is reported, never the label.
A label and value in one OCR line ("To: Jon Cole") are handled too.
"""
import re

from schema import Detection, OCRItem

S, P = "sensitive", "potentially_sensitive"
LABELS = {  # label text (lowercase, no colon) -> category
    "name": ["name", "full name", "first name", "last name", "name on card", "cardholder", "cardholder name",
             "customer", "patient", "employee", "contact", "to", "from", "cc", "assigned to", "recipient", "ship to"],
    "email": ["email", "e-mail", "email address", "email for receipt"],
    "phone": ["phone", "phone number", "mobile", "cell", "telephone", "tel"],
    "address": ["address", "street", "street address", "shipping address", "billing address", "home address",
                "mailing address", "address line 1", "address line 2", "city"],
    "date_of_birth": ["date of birth", "dob", "birthday", "birth date"],
    "card_expiry": ["expiry", "exp", "expiration", "expiration date", "expires", "valid thru", "expiry date"],
    "access_code": ["security code", "cvv", "cvc", "pin"],
    "credit_card": ["card number", "card"],
    "organization": ["company", "employer", "organization", "organisation"],
    "ssn": ["ssn", "social security number"],
    "bank_account": ["account number", "routing number", "account no"],
    "password": ["password"],
}
LABEL_OF = {text: cat for cat, texts in LABELS.items() for text in texts}
LEVEL = {"organization": P, "card_expiry": P}
VALID = {  # what a value must look like for its label
    "name": lambda v: 1 <= len(v.split()) <= 4 and len(v) <= 40 and not re.search(r"\d", v)
    and all(w[:1].isupper() for w in v.split()),
    "email": lambda v: "@" in v,
    "phone": lambda v: sum(c.isdigit() for c in v) >= 7,
    "address": lambda v: len(v) <= 80 and bool(re.search(r"\d", v)),
    "date_of_birth": lambda v: bool(re.search(r"\d", v)),
    "card_expiry": lambda v: bool(re.fullmatch(r"(0?[1-9]|1[0-2]) ?/ ?(\d{2}|\d{4})", v)),
    "access_code": lambda v: bool(re.fullmatch(r"\d{3,4}", v)),
    "credit_card": lambda v: sum(c.isdigit() for c in v) >= 12,
    "organization": lambda v: len(v) <= 60 and v[:1].isupper(),
    "ssn": lambda v: sum(c.isdigit() for c in v) >= 7,
    "bank_account": lambda v: sum(c.isdigit() for c in v) >= 6,
    "password": lambda v: len(v) >= 4 and " " not in v,
}
INLINE = re.compile(r"^\s*(?P<l>[A-Za-z][A-Za-z .'-]{0,24}?)\s*:\s*(?P<v>\S.*?)\s*$")


def _label(text):
    return LABEL_OF.get(text.strip().rstrip(":").strip().lower())


def _pair(label: OCRItem, items: list[OCRItem]):
    """The value box for a label: nearest to the right on its row, or just below in its column."""
    lx1, ly1, lx2, ly2 = label["box"]
    lh = max(ly2 - ly1, 1)
    best, dist = None, None
    for it in items:
        if it is label or _label(it["text"]):
            continue
        x1, y1, x2, y2 = it["box"]
        same_row = min(ly2, y2) - max(ly1, y1) >= 0.5 * min(lh, y2 - y1)
        below = min(lx2, x2) - max(lx1, x1) > 0 or abs(x1 - lx1) <= lh
        if same_row and 0 <= x1 - lx2 <= 20 * lh:  # beyond 8 line heights: checked below
            d = x1 - lx2
        elif below and 0 <= y1 - ly2 <= 1.5 * lh:
            d = y1 - ly2
        else:
            continue
        if dist is None or d < dist:
            best, dist = it, d
    if best is not None and dist > 8 * lh:  # only same-row matches get this far  # a wide form ("Date of birth" ... 400 px ... value):
        bx1 = best["box"][0]                                         # only if nothing at all sits between them
        if any(o is not label and o is not best and min(ly2, o["box"][3]) - max(ly1, o["box"][1]) > 0
               and o["box"][2] > lx2 and o["box"][0] < bx1 for o in items):
            return None
    return best


def _det(it, start, end, category):
    return Detection(ocr_id=it["id"], start=start, end=end, category=category, label=LEVEL.get(category, S),
                     score=round(0.85 * (0.6 + 0.4 * it["confidence"]), 4), source="fields")


def detect(items: list[OCRItem]) -> list[Detection]:
    out = []
    for it in items:
        m = INLINE.match(it["text"])
        if m and (cat := _label(m.group("l"))) and VALID[cat](m.group("v")):
            out.append(_det(it, m.start("v"), m.end("v"), cat))
            continue
        cat = _label(it["text"])
        if not cat:
            continue
        value = _pair(it, items)
        if value is not None and VALID[cat](value["text"].strip()):
            v = value["text"]
            out.append(_det(value, len(v) - len(v.lstrip()), len(v.rstrip()), cat))
    return out


if __name__ == "__main__":
    def item(i, text, box):
        return OCRItem(id=i, text=text, box=box, confidence=1.0)
    lab, val = item(0, "Expiry", [10, 10, 60, 26]), item(1, "05/27", [10, 40, 50, 56])   # below
    far = item(2, "Card number", [400, 10, 490, 26])                                   # no value near it
    row_l, row_v = item(3, "Full name", [10, 100, 90, 116]), item(4, "Brian Foster", [160, 100, 260, 116])
    head = item(5, "Name", [10, 200, 50, 216]); junk = item(6, "Edit profile", [10, 222, 90, 238])
    inline = item(7, "To: Jon Cole", [10, 300, 120, 316])
    wide_l, wide_v = item(8, "Date of birth", [10, 400, 110, 416]), item(9, "06/11/1987", [410, 400, 500, 416])  # 18 lh apart
    gap_l, gap_x, gap_v = item(10, "Phone", [10, 500, 60, 516]), item(11, "Edit", [200, 500, 240, 516]), item(12, "555-0101", [400, 500, 480, 516])
    got = {(d["ocr_id"], d["category"], d["start"], d["end"]) for d in detect([lab, val, far, row_l, row_v, head, junk, inline])}
    assert got == {(1, "card_expiry", 0, 5), (4, "name", 0, 12), (7, "name", 4, 12)}, got
    got = {(d["ocr_id"], d["category"]) for d in detect([wide_l, wide_v, gap_l, gap_x, gap_v])}
    assert got == {(9, "date_of_birth")}, got  # far value pairs; not across another box ("Edit")
    print("ok")
