"""Benchmark screenshots of chats, email, web pages and forms, with pixel-exact ground truth.

    python data/make_web.py            # writes data/web/dev/ and data/web/holdout/
    python data/make_web.py --check    # also draws the true boxes on one image per template, for eyeballing

Each page is HTML filled with fake values and rendered by headless Chrome. Every value that should be
hidden is a zero-padding inline <span data-pii="category" data-label="...">, and its boxes come from
Range.getClientRects() (one box per line fragment) times devicePixelRatio, then trimmed to the ink inside
them. So padding, borders and line spacing don't inflate them: the box is exactly the drawn letters.

Split: by template and seed, never per image. Two templates are held out entirely, and so is seed 3 of every
other template. Both variants of a page (light 2x, dark 1x) always land in the same split.

LABELLING POLICY (matches the categories in kinds.py)
Hide, label "sensitive":
  name           a private person's name: chat senders, contacts, To/From names, form fields, signatures
  email, phone   any email address or phone number (a business support line: "potentially_sensitive")
  address        street address (with or without city/ZIP); a city alone only in a person's address block
  credit_card, card_expiry, bank_account, iban, ssn, id_number, date_of_birth, password, access_code
Hide, label "potentially_sensitive":
  organization   a person's employer in a profile or signature
  ip_address     IP addresses
Not sensitive (look-alikes that must stay visible):
  initials in avatars, order and tracking numbers, invoice numbers, prices, dates and times that aren't a
  birthday, product names, UI labels and buttons, public companies and places in articles, @channel names.
Left out for now (not in kinds.py yet): usernames and @handles.

ALL DATA IS FAKE: Faker names and streets, emails at example.com/.net/.org, phones in the reserved
555-01xx range, payment-industry test card numbers, random passwords.
"""
import argparse
import html
import json
import random
import subprocess
import tempfile
from pathlib import Path

from faker import Faker

OUT = Path(__file__).resolve().parent / "web"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SEEDS = 4
HOLDOUT_TEMPLATES = {"profile", "ticket"}
HOLDOUT_SEED = 3
VARIANTS = [("light", 2), ("dark", 1)]
TEST_CARDS = ["4242 4242 4242 4242", "5555 5555 5555 4444", "3782 822463 10005", "6011 1111 1111 1117",
              "4000 0566 5566 5556", "5200 8282 8282 8210"]
FONTS = ["system-ui, -apple-system, sans-serif", "'Helvetica Neue', Arial, sans-serif", "Avenir Next, sans-serif",
         "Georgia, serif"]
EMOJI = ["👍", "😂", "🙏", "🎉", "👀", "✅", "🔥", ""]


def pii(value, category, label="sensitive"):
    return f'<span data-pii="{category}" data-label="{label}">{html.escape(str(value))}</span>'


class Fake:
    """Fake values for one page."""

    def __init__(self, seed):
        self.f = Faker("en_US")
        self.f.seed_instance(seed)
        self.r = random.Random(seed)

    def name(self):
        return self.f.name().replace("Dr. ", "").replace(" MD", "").replace(" PhD", "").replace(" DDS", "")

    def email(self, name=None):
        user = (name or self.f.name()).lower().replace(" ", self.r.choice([".", "_", ""])).replace("'", "")
        return f"{user}{self.r.choice(['', str(self.r.randint(1, 99))])}@example.{self.r.choice(['com', 'net', 'org'])}"

    def phone(self):
        n = f"555-01{self.r.randint(0, 99):02d}"
        return self.r.choice([f"({self.r.randint(201, 989)}) {n}", f"{self.r.randint(201, 989)}-{n}",
                              f"+1 {self.r.randint(201, 989)} {n.replace('-', ' ')}"])

    def street(self):
        return self.f.street_address()

    def city_line(self):
        return f"{self.f.city()}, {self.f.state_abbr()} {self.f.zipcode()}"

    def card(self):
        return self.r.choice(TEST_CARDS)

    def expiry(self):
        return f"{self.r.randint(1, 12):02d}/{self.r.randint(27, 32)}"

    def password(self):
        chars = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%&"
        return "".join(self.r.choice(chars) for _ in range(self.r.randint(10, 14)))

    def dob(self):
        return self.f.date_of_birth(minimum_age=18, maximum_age=80).strftime(self.r.choice(["%m/%d/%Y", "%b %d, %Y"]))

    def time(self):
        return f"{self.r.randint(1, 12)}:{self.r.randint(0, 59):02d} {self.r.choice(['AM', 'PM'])}"

    def order(self):
        return f"#{self.r.randint(100000, 999999)}"

    def price(self):
        return f"${self.r.randint(5, 400)}.{self.r.randint(0, 99):02d}"

    def initials(self, name):
        return "".join(w[0] for w in name.split()[:2])


# ---------------------------------------------------------------- templates: body html, (w, h), type
def chat(k: Fake):
    people = [k.name() for _ in range(3)]
    lines = [
        (0, f"hey, can you send me the wifi password? {k.r.choice(EMOJI)}"),
        (1, f"sure, it's {pii(k.password(), 'password')}"),
        (2, f"also my new number is {pii(k.phone(), 'phone')} if you need it"),
        (0, f"thanks! order {k.order()} shipped, it was {k.price()} {k.r.choice(EMOJI)}"),
        (1, f"send the invoice to {pii(k.email(people[1]), 'email')} please"),
        (2, f"I moved to {pii(k.street(), 'address')} last week"),
        (0, f"sounds good, see you at {k.time()}"),
    ]
    k.r.shuffle(lines)
    rows = []
    for who, msg in lines:
        n = people[who]
        rows.append(f'<div class="msg"><div class="av">{k.initials(n)}</div><div><div class="meta">'
                    f'<b>{pii(n, "name")}</b> <span class="muted">{k.time()}</span></div><div>{msg}</div></div></div>')
    side = "".join(f'<div class="ch"># {c}</div>' for c in k.r.sample(["general", "random", "design", "launch",
                                                                       "support", "team-updates"], 4))
    return (f'<div class="row"><div class="side"><div class="muted small">Channels</div>{side}</div>'
            f'<div class="main">{"".join(rows)}</div></div>'), (960, 680), "chat"


def email_read(k: Fake):
    sender, me = k.name(), k.name()
    return (f'<div class="pad"><h2>Re: {k.r.choice(["Lease renewal", "Your appointment", "Quarterly report", "Payment details"])}</h2>'
            f'<div class="meta"><b>{pii(sender, "name")}</b> &lt;{pii(k.email(sender), "email")}&gt;'
            f' <span class="muted">{k.time()}</span></div>'
            f'<div class="muted">To: {pii(me, "name")}</div><hr>'
            f'<p>Hi {pii(me.split()[0], "name")},</p>'
            f'<p>Thanks for getting back to me. Your account number is {pii(k.r.randint(10**9, 10**10 - 1), "bank_account")} '
            f'and the payment of {k.price()} is due on the 15th. Reference {k.order()}.</p>'
            f'<p>You can reach me at {pii(k.phone(), "phone")} any time before 5.</p>'
            f'<p>Best,<br>{pii(sender, "name")}<br>{pii(k.f.company(), "organization", "potentially_sensitive")}<br>'
            f'{pii(k.street(), "address")}<br>{pii(k.city_line(), "address")}</p></div>'), (980, 720), "email"


def inbox(k: Fake):
    rows = []
    for _ in range(9):
        n = k.name()
        subj = k.r.choice(["Your order has shipped", "Lunch on Friday?", "Invoice " + k.order(), "Re: project update",
                           "Weekly digest", "Password reset", "Photos from the trip", "Contract draft"])
        rows.append(f'<div class="irow"><div class="av">{k.initials(n)}</div><b class="w">{pii(n, "name")}</b>'
                    f'<span class="w2">{subj} <span class="muted">— {k.f.sentence(nb_words=8)}</span></span>'
                    f'<span class="muted">{k.time()}</span></div>')
    return f'<div class="pad"><h2>Inbox</h2>{"".join(rows)}</div>', (1100, 680), "inbox"


def settings(k: Fake):
    n = k.name()
    fields = [("Full name", pii(n, "name")), ("Email", pii(k.email(n), "email")), ("Phone", pii(k.phone(), "phone")),
              ("Date of birth", pii(k.dob(), "date_of_birth")), ("Address", pii(k.street(), "address")),
              ("City", pii(k.city_line(), "address")), ("Language", "English (US)"), ("Time zone", "Pacific Time"),
              ("Plan", k.r.choice(["Free", "Pro", "Team"]))]
    rows = "".join(f'<div class="frow"><div class="lab">{a}</div><div class="inp">{b}</div></div>' for a, b in fields)
    return f'<div class="pad"><h2>Account settings</h2>{rows}<div class="btn">Save changes</div></div>', (860, 720), "form"


def checkout(k: Fake):
    n = k.name()
    f = lambda lab, val: f'<div class="col"><div class="lab">{lab}</div><div class="inp">{val}</div></div>'  # noqa: E731
    return (f'<div class="pad"><h2>Checkout</h2><div class="grid">'
            f'{f("Name on card", pii(n, "name"))}{f("Card number", pii(k.card(), "credit_card"))}'
            f'{f("Expiry", pii(k.expiry(), "card_expiry", "potentially_sensitive"))}{f("Security code", pii(k.r.randint(100, 999), "access_code"))}'
            f'{f("Shipping address", pii(k.street(), "address"))}{f("City", pii(k.city_line(), "address"))}'
            f'{f("Email for receipt", pii(k.email(n), "email"))}{f("Promo code", "SPRING" + str(k.r.randint(10, 30)))}</div>'
            f'<div class="muted">Subtotal {k.price()} · Shipping {k.price()} · Order {k.order()}</div>'
            f'<div class="btn">Pay now</div></div>'), (900, 720), "form"


def profile(k: Fake):
    n = k.name()
    return (f'<div class="pad card"><div class="av big">{k.initials(n)}</div><h2>{pii(n, "name")}</h2>'
            f'<div class="muted">{k.f.job()} at {pii(k.f.company(), "organization", "potentially_sensitive")}</div><hr>'
            f'<div>✉️ {pii(k.email(n), "email")}</div><div>📞 {pii(k.phone(), "phone")}</div>'
            f'<div>📍 {pii(k.street(), "address")}, {pii(k.city_line(), "address")}</div>'
            f'<div class="muted">Member since {k.r.randint(2015, 2025)} · {k.r.randint(3, 400)} connections</div></div>'),\
        (760, 600), "profile"


def order_page(k: Fake):
    n = k.name()
    items = "".join(f'<div class="frow"><div>{k.f.catch_phrase()}</div><div>{k.price()}</div></div>' for _ in range(3))
    return (f'<div class="pad"><h2>Thanks for your order!</h2><div class="muted">Order {k.order()} · Tracking '
            f'1Z{k.r.randint(10**9, 10**10 - 1)}</div>{items}<hr><b>Ship to</b><div>{pii(n, "name")}</div>'
            f'<div>{pii(k.street(), "address")}</div><div>{pii(k.city_line(), "address")}</div>'
            f'<div class="muted">Questions? Call us at {pii("1-800-555-0100", "phone", "potentially_sensitive")}</div></div>'), (860, 680), "order"


def article(k: Fake):
    cos = k.r.sample(["Apple", "Microsoft", "Toyota", "Spotify", "Nike", "Samsung", "Airbus"], 3)
    places = k.r.sample(["Paris", "Tokyo", "Chicago", "Berlin", "Toronto", "Seoul"], 2)
    return (f'<div class="pad serif"><h2>{cos[0]} and {cos[1]} announce a partnership in {places[0]}</h2>'
            f'<div class="muted">{k.r.randint(2, 9)} min read · Updated {k.time()}</div>'
            f'<p>{cos[0]} said on Tuesday that it would open a new office in {places[0]}, adding about '
            f'{k.r.randint(200, 900)} jobs. Shares of {cos[2]} rose {k.r.randint(1, 9)}% after the news.</p>'
            f'<p>{k.f.paragraph(nb_sentences=4)}</p><p>The deal is expected to close in {places[1]} by spring, '
            f'according to a statement. {k.f.paragraph(nb_sentences=3)}</p></div>'), (900, 700), "article"


def ticket(k: Fake):
    n, agent = k.name(), k.name()
    return (f'<div class="pad"><h2>Ticket {k.order()} · Billing</h2>'
            f'<div class="frow"><div class="lab">Customer</div><div>{pii(n, "name")}</div></div>'
            f'<div class="frow"><div class="lab">Phone</div><div>{pii(k.phone(), "phone")}</div></div>'
            f'<div class="frow"><div class="lab">SSN</div><div>{pii(k.f.ssn(), "ssn")}</div></div>'
            f'<div class="frow"><div class="lab">Assigned to</div><div>{pii(agent, "name")}</div></div><hr>'
            f'<p><b>{pii(n, "name")}</b> <span class="muted">{k.time()}</span><br>I was charged twice ({k.price()}). '
            f'My card ends in 4242 and my email is {pii(k.email(n), "email")}.</p>'
            f'<p><b>{pii(agent, "name")}</b> <span class="muted">{k.time()}</span><br>Sorry about that! I have refunded '
            f'it, you should see it in 3-5 business days {k.r.choice(EMOJI)}</p></div>'), (900, 720), "ticket"


TEMPLATES = {"chat": chat, "email": email_read, "inbox": inbox, "settings": settings, "checkout": checkout,
             "profile": profile, "order": order_page, "article": article, "ticket": ticket}

CSS = """
body{margin:0;font-family:%(font)s;font-size:%(size)spx;background:var(--bg);color:var(--fg);overflow:hidden}
.light{--bg:#fff;--fg:#1d1d1f;--muted:#8a8a8e;--line:#e5e5ea;--field:#f5f5f7;--av:#d8d4f0}
.dark{--bg:#1e1f22;--fg:#e8e8ea;--muted:#8d8f96;--line:#33353a;--field:#2b2d31;--av:#4a4f8c}
.muted{color:var(--muted)} .small{font-size:.8em} h2{font-size:1.4em;margin:.2em 0 .6em}
.pad{padding:24px 28px} .row{display:flex;height:100vh} .side{width:200px;padding:20px;border-right:1px solid var(--line)}
.ch{padding:6px 0;color:var(--muted)} .main{flex:1;padding:16px 24px}
.msg{display:flex;gap:12px;margin:0 0 14px} .meta{margin-bottom:2px}
.av{width:36px;height:36px;border-radius:50%%;background:var(--av);display:flex;align-items:center;
    justify-content:center;font-size:.8em;font-weight:600;flex:none}
.av.big{width:72px;height:72px;font-size:1.4em} .card{max-width:560px}
.irow{display:flex;gap:14px;align-items:center;padding:10px 0;border-bottom:1px solid var(--line);white-space:nowrap}
.w{width:170px;overflow:hidden} .w2{flex:1;overflow:hidden;text-overflow:clip}
.frow{display:flex;gap:18px;align-items:center;padding:8px 0} .lab{width:150px;color:var(--muted)}
.inp{flex:1;background:var(--field);border:1px solid var(--line);border-radius:8px;padding:8px 12px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px 20px;margin-bottom:16px} .col .lab{width:auto;margin-bottom:4px}
.btn{display:inline-block;margin-top:16px;padding:9px 18px;border-radius:8px;background:#4f55c4;color:#fff}
hr{border:0;border-top:1px solid var(--line);margin:14px 0} .serif{font-family:Georgia,serif;max-width:760px}
"""

SCRIPT = """<script>
const out=[];
for (const s of document.querySelectorAll('[data-pii]')) {
  const r=document.createRange(); r.selectNodeContents(s);
  for (const b of r.getClientRects()) out.push({text:s.textContent, category:s.dataset.pii, label:s.dataset.label,
    box:[b.left,b.top,b.right,b.bottom].map(v=>Math.round(v*devicePixelRatio))});
}
const p=document.createElement('pre'); p.id='gt'; p.style.display='none';
p.textContent=JSON.stringify({dpr:devicePixelRatio, w:innerWidth*devicePixelRatio, h:innerHeight*devicePixelRatio, regions:out});
document.body.appendChild(p);
</script>"""


def chrome(args):
    return subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--virtual-time-budget=1500",
                           *args], capture_output=True, text=True, timeout=60).stdout


def render(name, body, size, theme, dpr, font, fsize, out_dir):
    w, h = size
    page = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS % {"font": font, "size": fsize}}</style>'
            f'</head><body class="{theme}">{body}{SCRIPT}</body></html>')
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as fh:
        fh.write(page)
    url = Path(fh.name).as_uri()
    common = [f"--force-device-scale-factor={dpr}", f"--window-size={w},{h}"]
    dom = chrome([*common, "--dump-dom", url])
    gt = json.loads(html.unescape(dom.split('<pre id="gt" style="display: none;">')[1].split("</pre>")[0]))
    png = out_dir / f"{name}.png"
    chrome([*common, f"--screenshot={png}", url])
    Path(fh.name).unlink()
    import cv2
    H, W = cv2.imread(str(png)).shape[:2]  # the screenshot, not innerHeight: headless can report a shorter viewport
    regions = []
    for r in gt["regions"]:  # clip to the visible page; drop values that are mostly cut off at the edge
        x1, y1, x2, y2 = r["box"]
        cx1, cy1, cx2, cy2 = max(0, x1), max(0, y1), min(W, x2), min(H, y2)
        if cx2 > cx1 and cy2 > cy1 and (cx2 - cx1) * (cy2 - cy1) >= 0.5 * (x2 - x1) * (y2 - y1):
            regions.append({**r, "box": [cx1, cy1, cx2, cy2]})
    return {"image": png.name, "regions": tighten(png, regions)}


def tighten(png, regions):
    """Shrink each box to the ink inside it. The browser's inline box includes line spacing above and
    below the letters, which no redaction needs to cover, and which would make a box that hides every
    letter score as partly covered."""
    import cv2
    import numpy as np
    gray = cv2.imread(str(png), cv2.IMREAD_GRAYSCALE).astype(int)
    out = []
    for r in regions:
        x1, y1, x2, y2 = r["box"]
        crop = gray[y1:y2, x1:x2]
        bg = np.median(np.concatenate([crop[0], crop[-1], crop[:, 0], crop[:, -1]]))
        ink = np.abs(crop - bg) > 40
        rows, cols = np.where(ink.any(1))[0], np.where(ink.any(0))[0]
        if len(rows) and len(cols):
            r = {**r, "box": [int(x1 + cols[0]), int(y1 + rows[0]), int(x1 + cols[-1] + 1), int(y1 + rows[-1] + 1)]}
        out.append(r)
    return out


def draw_check(out_dir, ann):
    import cv2
    img = cv2.imread(str(out_dir / ann["image"]))
    for r in ann["regions"]:
        x1, y1, x2, y2 = r["box"]
        cv2.rectangle(img, (x1, y1), (x2, y2), (0, 0, 255), 1)
    check = OUT / "check"
    check.mkdir(exist_ok=True)
    cv2.imwrite(str(check / ann["image"]), img)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    counts = {"dev": 0, "holdout": 0}
    for tname, make in TEMPLATES.items():
        for seed in range(SEEDS):
            split = "holdout" if tname in HOLDOUT_TEMPLATES or seed == HOLDOUT_SEED else "dev"
            out_dir = OUT / split
            out_dir.mkdir(parents=True, exist_ok=True)
            k = Fake(seed * 1000 + list(TEMPLATES).index(tname))
            body, size, kind = make(k)
            font, fsize = k.r.choice(FONTS if kind == "article" else FONTS[:3]), k.r.choice([13, 14, 15, 16])
            for theme, dpr in VARIANTS:
                name = f"{tname}_s{seed}_{theme}{dpr}x"
                ann = render(name, body, size, theme, dpr, font, fsize, out_dir)
                ann.update(type=kind, group=f"{tname}_s{seed}")
                (out_dir / f"{name}.json").write_text(json.dumps(ann, indent=1))
                counts[split] += 1
                if args.check and seed == 0 and theme == "light":
                    draw_check(out_dir, ann)
    print(counts)


if __name__ == "__main__":
    main()
