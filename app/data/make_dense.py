"""Dense screenshots: lots of numbers, codes and names on one screen, where false alarms hide.

    python data/make_dense.py sealed           # data/sealed/: 100 images, scored once and never tuned on
    python data/make_dense.py round N T1,T2..  # data/rounds/N/: fresh pages of the named round templates

Same labelling policy and ground truth as make_web.py (it reuses its renderer). ALL DATA IS FAKE.
Sealed templates and round templates never overlap, so the sealed score measures whether a night of
fixes generalises to screen types the fixes never saw.
"""
import json
import sys
from pathlib import Path

from make_web import EMOJI, FONTS, Fake, pii, render

DATA = Path(__file__).resolve().parent
STYLE = """<style>table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{border:1px solid var(--line);padding:3px 6px;text-align:left;white-space:nowrap;overflow:hidden}
th{color:var(--muted);font-weight:500}.mono{font-family:Menlo,monospace;font-size:.9em;white-space:pre}
.tiles{display:flex;gap:12px;margin-bottom:12px}.tile{flex:1;border:1px solid var(--line);border-radius:8px;padding:10px}
.big{font-size:1.6em}.cal{display:grid;grid-template-columns:repeat(7,1fr);gap:2px}.day{border:1px solid var(--line);
min-height:78px;padding:3px;font-size:.8em;overflow:hidden}</style>"""


def key(k, prefix, n=24, chars="ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789"):
    return prefix + "".join(k.r.choice(chars) for _ in range(n))


def ip(k):
    return f"10.{k.r.randint(0, 255)}.{k.r.randint(0, 255)}.{k.r.randint(1, 254)}"


def num(k, a, b):
    return f"{k.r.randint(a, b):,}"


# ------------------------------------------------------------ sealed templates
def spreadsheet(k):
    head = "<tr><th></th>" + "".join(f"<th>{c}</th>" for c in "ABCDEFG") + "</tr>"
    cols = "<tr><td>1</td><td>Name</td><td>Email</td><td>Phone</td><td>Region</td><td>Q3</td><td>Q4</td><td>Δ</td></tr>"
    rows = []
    for i in range(2, 22):
        n = k.name()
        rows.append(f"<tr><td>{i}</td><td>{pii(n, 'name')}</td><td>{pii(k.email(n), 'email')}</td>"
                    f"<td>{pii(k.phone(), 'phone')}</td><td>{k.r.choice(['West', 'East', 'EMEA', 'APAC'])}</td>"
                    f"<td>{num(k, 1000, 99999)}</td><td>{num(k, 1000, 99999)}</td><td>{k.r.randint(-40, 60)}%</td></tr>")
    return f'{STYLE}<div class="pad"><div class="muted small">Q4 pipeline.xlsx — Sheet1</div><table>{head}{cols}{"".join(rows)}</table></div>', (1100, 760)


def dashboard(k):
    tiles = "".join(f'<div class="tile"><div class="muted small">{t}</div><div class="big">{v}</div>'
                    f'<div class="small muted">{k.r.choice(["+", "-"])}{k.r.randint(1, 30)}% vs last week</div></div>'
                    for t, v in [("Revenue", f"${num(k, 10000, 990000)}"), ("Orders", num(k, 100, 9999)),
                                 ("Conversion", f"{k.r.randint(1, 9)}.{k.r.randint(0, 99)}%"), ("Refunds", num(k, 1, 300))])
    rows = "".join(f"<tr><td>{k.order()}</td><td>{pii(k.name(), 'name')}</td><td>{k.price()}</td>"
                   f"<td>{k.r.choice(['Paid', 'Refunded', 'Pending'])}</td><td>{k.time()}</td>"
                   f"<td>SKU-{k.r.randint(10000, 99999)}</td></tr>" for _ in range(12))
    return (f'{STYLE}<div class="pad"><h2>Store overview</h2><div class="tiles">{tiles}</div><table><tr><th>Order</th>'
            f'<th>Customer</th><th>Total</th><th>Status</th><th>Time</th><th>Item</th></tr>{rows}</table></div>'), (1100, 720)


def sports(k):
    teams = ["Hawks", "Bears", "Lions", "Comets", "Rovers", "Kings", "Storm", "Pilots", "Owls", "Giants"]
    rows = "".join(f"<tr><td>{i}</td><td>{t}</td><td>{k.r.randint(2, 30)}</td><td>{k.r.randint(2, 30)}</td>"
                   f"<td>{k.r.randint(0, 9)}</td><td>.{k.r.randint(200, 800)}</td><td>{k.r.randint(-50, 90):+d}</td>"
                   f"<td>W{k.r.randint(1, 5)}</td></tr>" for i, t in enumerate(k.r.sample(teams, 10), 1))
    plays = "".join(f"<div>Q{k.r.randint(1, 4)} {k.r.randint(0, 11)}:{k.r.randint(0, 59):02d} — #{k.r.randint(1, 99)} "
                    f"{k.r.choice(['3PT', 'FT', 'Layup', 'Rebound', 'Foul'])} {k.r.randint(50, 130)}-{k.r.randint(50, 130)}</div>"
                    for _ in range(10))
    return (f'{STYLE}<div class="pad"><h2>Standings · Week {k.r.randint(1, 17)}</h2><table><tr><th>#</th><th>Team</th>'
            f'<th>W</th><th>L</th><th>T</th><th>PCT</th><th>DIFF</th><th>STRK</th></tr>{rows}</table>'
            f'<hr><div class="small">{plays}</div></div>'), (1000, 760)


def code(k):
    lines = [
        "import os", "from datetime import timedelta", "",
        f"API_KEY = \"{pii(key(k, 'sk_live_'), 'api_key')}\"",
        f"DATABASE_URL = \"{pii(f'postgres://admin:{k.password()}@db.internal:5432/prod', 'connection_string')}\"",
        f"SUPPORT_EMAIL = \"{pii(k.email(), 'email')}\"",
        f"BUILD_ID = \"{k.r.randint(10**7, 10**8)}-{''.join(k.r.choice('abcdef0123456789') for _ in range(7))}\"",
        f"MAX_RETRIES = {k.r.randint(2, 9)}", f"TIMEOUT = timedelta(seconds={k.r.randint(10, 90)})", "",
        "def handleRequest404Fallback(req, userId2):", "    cacheKey = f\"user:{userId2}:v3\"",
        f"    if req.status in (401, 403, 404, 429):", f"        return retryWithBackoff(req, attempt={k.r.randint(1, 5)})",
        f"    # {k.r.choice(['TODO', 'FIXME'])}(#{k.r.randint(100, 9999)}): migrate to OAuth2PKCE flow",
        f"    return renderTemplate(\"dashboard_v{k.r.randint(2, 9)}.html\", items=req.items[:{k.r.randint(10, 50)}])",
    ]
    nums = "".join(f"<div>{i}</div>" for i in range(1, len(lines) + 1))
    return (f'{STYLE}<div class="row" style="height:auto"><div class="mono muted" style="padding:16px;text-align:right">{nums}</div>'
            f'<div class="mono" style="padding:16px">{"<br>".join(lines)}</div></div>'), (1100, 560)


def terminal(k):
    user = k.email()
    out = [
        f"$ git log -3 --format='%h %an &lt;%ae&gt; %s'",
        *[f"{''.join(k.r.choice('abcdef0123456789') for _ in range(7))} {pii(n, 'name')} &lt;{pii(k.email(n), 'email')}&gt; "
          f"{k.r.choice(['fix flaky test', 'bump deps to 4.2.1', 'refactor auth v2'])}" for n in (k.name(), k.name(), k.name())],
        f"$ ssh deploy@{pii(ip(k), 'ip_address', 'potentially_sensitive')}",
        f"Last login: {k.time()} from {pii(ip(k), 'ip_address', 'potentially_sensitive')}",
        f"$ export AWS_SECRET_ACCESS_KEY={pii(key(k, '', 40), 'aws_secret_key')}",
        "$ docker ps", "CONTAINER ID   IMAGE              PORTS                    STATUS",
        *[f"{''.join(k.r.choice('abcdef0123456789') for _ in range(12))}   node:20.{k.r.randint(1, 11)}.1   "
          f"0.0.0.0:{k.r.randint(3000, 9000)}->{k.r.randint(3000, 9000)}/tcp   Up {k.r.randint(2, 59)} min" for _ in range(3)],
        f"$ npm test", f"Tests: {k.r.randint(100, 900)} passed, {k.r.randint(0, 5)} skipped ({k.r.randint(2, 40)}.{k.r.randint(0, 9)}s)",
    ]
    return f'{STYLE}<div class="mono" style="padding:16px">{"<br>".join(out)}</div>', (1100, 520)


def calendar(k):
    cells = []
    for d in range(1, 36):
        ev = ""
        if k.r.random() < 0.45:
            ev = f"<div>{k.time()} {k.r.choice(['Standup', 'Sprint review', '1:1', 'Design sync', 'Lunch'])}</div>"
        if k.r.random() < 0.25:
            ev += f"<div>{k.r.choice(['Call with', 'Coffee w/', 'Interview:'])} {pii(k.name(), 'name')}</div>"
        if k.r.random() < 0.08:
            ev += f"<div>Dial-in {pii(k.phone(), 'phone')}</div>"
        cells.append(f'<div class="day"><b>{(d - 1) % 31 + 1}</b>{ev}</div>')
    days = "".join(f'<div class="muted small">{d}</div>' for d in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
    return f'{STYLE}<div class="pad"><h2>{k.r.choice(["March", "October", "July"])} 2027</h2><div class="cal">{days}{"".join(cells)}</div></div>', (1100, 620)


def receipt(k):
    n = k.name()
    items = "".join(f'<div class="frow"><div style="flex:1">{k.r.randint(1, 4)} x {k.f.word().title()} {k.r.randint(100, 999)}g</div>'
                    f'<div>{k.price()}</div></div>' for _ in range(9))
    return (f'{STYLE}<div class="pad mono" style="max-width:420px;white-space:normal"><b>CORNER MARKET #{k.r.randint(10, 99)}</b>'
            f'<div>{k.f.street_address()}</div><div>Store {k.r.randint(1000, 9999)} · Reg {k.r.randint(1, 9)} · Tr {k.r.randint(10000, 99999)}</div>'
            f'<hr>{items}<hr><div class="frow"><div style="flex:1">TOTAL</div><div>{k.price()}</div></div>'
            f'<div>VISA **** {k.r.randint(1000, 9999)}  AUTH {k.r.randint(100000, 999999)}</div>'
            f'<div>Member: {pii(n, "name")} · {pii(k.phone(), "phone")}</div><div>{k.time()} · {k.r.randint(1, 12)}/{k.r.randint(1, 28)}/27</div></div>'), (560, 760)


SEALED = {"spreadsheet": spreadsheet, "dashboard": dashboard, "sports": sports, "code": code,
          "terminal": terminal, "calendar": calendar, "receipt": receipt}
# ------------------------------------------------------------ round templates (never the sealed types)
def bank(k):
    n = k.name()
    rows = "".join(f"<tr><td>{k.r.randint(1, 12)}/{k.r.randint(1, 28)}</td><td>{k.r.choice(['POS', 'ACH', 'ATM', 'WIRE'])} "
                   f"{k.f.company().upper()[:18]} {k.r.randint(1000, 9999)}</td><td>REF {k.r.randint(10**9, 10**10 - 1)}</td>"
                   f"<td>-{k.price()}</td><td>${num(k, 100, 20000)}.{k.r.randint(0, 99):02d}</td></tr>" for _ in range(14))
    return (f'{STYLE}<div class="pad"><h2>Checking ••{k.r.randint(1000, 9999)}</h2><div class="muted">{pii(n, "name")} · '
            f'{pii(k.street(), "address")}</div><div class="tiles"><div class="tile">Available<div class="big">${num(k, 100, 50000)}.{k.r.randint(10, 99)}</div></div>'
            f'<div class="tile">Routing {pii(str(k.r.randint(10**8, 10**9 - 1)), "bank_account")}</div><div class="tile">Account '
            f'{pii(str(k.r.randint(10**9, 10**12)), "bank_account")}</div></div><table><tr><th>Date</th><th>Description</th>'
            f'<th>Reference</th><th>Amount</th><th>Balance</th></tr>{rows}</table></div>'), (1100, 720)


def feed(k):
    posts = []
    for _ in range(6):
        n = k.name()
        posts.append(f'<div class="msg"><div class="av">{k.initials(n)}</div><div><b>{pii(n, "name")}</b> <span class="muted">'
                     f'@{n.split()[0].lower()}{k.r.randint(1, 999)} · {k.r.randint(1, 59)}m</span><div>{k.f.sentence(nb_words=12)}</div>'
                     f'<div class="muted small">♥ {num(k, 1, 9999)}  ↻ {num(k, 1, 999)}  💬 {k.r.randint(0, 300)}  '
                     f'{k.r.randint(1, 99)}.{k.r.randint(0, 9)}K views</div></div></div>')
    trends = "".join(f'<div class="small"><span class="muted">Trending</span><br>#{k.f.word().title()}{k.r.randint(2020, 2027)} · '
                     f'{num(k, 1000, 99000)} posts</div>' for _ in range(6))
    return f'{STYLE}<div class="row"><div class="main">{"".join(posts)}</div><div class="side" style="width:260px">{trends}</div></div>', (1000, 800)


def admin(k):
    rows = []
    for _ in range(16):
        n = k.name()
        rows.append(f"<tr><td>usr_{k.r.randint(10**5, 10**6)}</td><td>{pii(n, 'name')}</td><td>{pii(k.email(n), 'email')}</td>"
                    f"<td>{k.r.choice(['Admin', 'Editor', 'Viewer'])}</td><td>{pii(ip(k), 'ip_address', 'potentially_sensitive')}</td>"
                    f"<td>{k.r.randint(1, 30)}d ago</td><td>{k.r.choice(['2FA', '—'])}</td><td>v{k.r.randint(1, 9)}.{k.r.randint(0, 20)}.{k.r.randint(0, 9)}</td></tr>")
    return (f'{STYLE}<div class="pad"><h2>Users ({num(k, 100, 9000)})</h2><table><tr><th>ID</th><th>Name</th><th>Email</th>'
            f'<th>Role</th><th>Last IP</th><th>Seen</th><th>MFA</th><th>Client</th></tr>{"".join(rows)}</table></div>'), (1150, 700)


def flight(k):
    n = k.name()
    legs = "".join(f'<div class="frow"><b>{k.r.choice(["UA", "DL", "AA", "BA"])} {k.r.randint(100, 2999)}</b><div>{a} → {b}</div>'
                   f'<div>{k.time()} – {k.time()}</div><div>Seat {k.r.randint(1, 40)}{k.r.choice("ABCDEF")}</div><div>Gate {k.r.choice("ABC")}{k.r.randint(1, 60)}</div>'
                   f'<div class="muted">{k.r.randint(1, 13)}h {k.r.randint(0, 59)}m</div></div>'
                   for a, b in [("SFO", "JFK"), ("JFK", "LHR"), ("LHR", "CDG")])
    return (f'{STYLE}<div class="pad"><h2>Trip to Paris · Confirmation {"".join(k.r.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))}</h2>'
            f'{legs}<hr><div class="frow"><div class="lab">Passenger</div><div>{pii(n, "name")}</div></div>'
            f'<div class="frow"><div class="lab">Passport</div><div>{pii(str(k.r.randint(10**8, 10**9 - 1)), "id_number")}</div></div>'
            f'<div class="frow"><div class="lab">Date of birth</div><div>{pii(k.dob(), "date_of_birth")}</div></div>'
            f'<div class="frow"><div class="lab">Mobile</div><div>{pii(k.phone(), "phone")}</div></div>'
            f'<div class="frow"><div class="lab">Ticket</div><div>{k.r.randint(10**12, 10**13 - 1)}</div></div>'
            f'<div class="frow"><div class="lab">Fare</div><div>{k.price()} · {num(k, 1000, 90000)} miles</div></div></div>'), (1000, 720)


def stocks(k):
    rows = "".join(f"<tr><td>{t}</td><td>{k.r.randint(1, 900)}</td><td>${k.r.randint(10, 900)}.{k.r.randint(0, 99):02d}</td>"
                   f"<td>{k.r.choice(['+', '-'])}{k.r.randint(0, 9)}.{k.r.randint(0, 99):02d}%</td><td>${num(k, 1000, 900000)}</td>"
                   f"<td>{k.r.randint(1, 99)}.{k.r.randint(0, 9)}M</td></tr>"
                   for t in k.r.sample(["AAPL", "MSFT", "NVDA", "AMZN", "TSLA", "META", "GOOG", "JPM", "V", "XOM", "KO", "DIS"], 12))
    return (f'{STYLE}<div class="pad"><h2>Portfolio · {pii(k.name(), "name")}</h2><div class="muted">Account '
            f'{pii(f"{k.r.randint(1000, 9999)}-{k.r.randint(1000, 9999)}", "bank_account")} · Individual</div>'
            f'<table><tr><th>Symbol</th><th>Shares</th><th>Price</th><th>Day</th><th>Value</th><th>Volume</th></tr>{rows}</table></div>'), (1000, 680)


def medical(k):
    n = k.name()
    labs = "".join(f"<tr><td>{t}</td><td>{k.r.randint(1, 300)}.{k.r.randint(0, 9)}</td><td>{u}</td><td>{a}-{b}</td>"
                   f"<td>{k.r.randint(1, 12)}/{k.r.randint(1, 28)}/26</td><td>{k.r.choice(['', 'H', 'L'])}</td></tr>"
                   for t, u, a, b in [("Glucose", "mg/dL", 70, 99), ("HbA1c", "%", 4, 5.6), ("LDL", "mg/dL", 0, 99),
                                      ("TSH", "mIU/L", 0.4, 4.0), ("Hemoglobin", "g/dL", 13, 17), ("WBC", "K/uL", 4, 11),
                                      ("Platelets", "K/uL", 150, 400), ("Creatinine", "mg/dL", 0.7, 1.3)])
    return (f'{STYLE}<div class="pad"><h2>Lab results</h2><div class="grid"><div>Patient: {pii(n, "name")}</div>'
            f'<div>DOB: {pii(k.dob(), "date_of_birth")}</div><div>MRN: {pii(str(k.r.randint(10**6, 10**7)), "id_number")}</div>'
            f'<div>Provider: Dr. {pii(k.f.last_name(), "name")}</div><div>Encounter {k.r.randint(10**5, 10**6)}</div>'
            f'<div>Room {k.r.randint(100, 499)}{k.r.choice("AB")}</div></div><table><tr><th>Test</th><th>Result</th><th>Units</th>'
            f'<th>Range</th><th>Date</th><th>Flag</th></tr>{labs}</table></div>'), (1000, 680)


def payroll(k):
    rows = []
    for _ in range(12):
        n = k.name()
        rows.append(f"<tr><td>E{k.r.randint(1000, 9999)}</td><td>{pii(n, 'name')}</td><td>{k.f.job()[:22]}</td>"
                    f"<td>${num(k, 40000, 220000)}</td><td>{k.r.randint(60, 90)}.{k.r.randint(0, 99):02d}</td>"
                    f"<td>{pii(k.f.ssn(), 'ssn')}</td><td>CC-{k.r.randint(100, 999)}</td></tr>")
    return (f'{STYLE}<div class="pad"><h2>Payroll run · Period {k.r.randint(1, 26)} of 26</h2><table><tr><th>Emp #</th>'
            f'<th>Name</th><th>Title</th><th>Salary</th><th>Hours</th><th>SSN</th><th>Cost ctr</th></tr>{"".join(rows)}</table></div>'), (1150, 640)


def kanban(k):
    cols = []
    for c in ["Backlog", "In progress", "Review", "Done"]:
        cards = "".join(f'<div class="tile small" style="margin-bottom:8px"><div class="muted">ENG-{k.r.randint(100, 4999)} · '
                        f'{k.r.choice(["P0", "P1", "P2"])} · {k.r.randint(1, 13)} pts</div><div>{k.f.bs().capitalize()}</div>'
                        f'<div class="muted">{pii(k.name(), "name")} · due {k.r.randint(1, 12)}/{k.r.randint(1, 28)}</div></div>'
                        for _ in range(k.r.randint(2, 4)))
        cols.append(f'<div style="flex:1"><b>{c}</b> <span class="muted">{k.r.randint(2, 30)}</span>{cards}</div>')
    return f'{STYLE}<div class="pad"><h2>Sprint {k.r.randint(10, 99)}</h2><div class="tiles">{"".join(cols)}</div></div>', (1150, 720)


def crypto(k):
    rows = "".join(f"<tr><td>{k.r.choice(['Sent', 'Received', 'Swap'])}</td><td>{k.r.randint(0, 99)}.{k.r.randint(0, 9999):04d} "
                   f"{k.r.choice(['ETH', 'BTC', 'SOL', 'USDC'])}</td><td>0x{''.join(k.r.choice('0123456789abcdef') for _ in range(6))}…"
                   f"{''.join(k.r.choice('0123456789abcdef') for _ in range(4))}</td><td>{k.r.randint(1, 30)} Dec</td>"
                   f"<td>${num(k, 10, 50000)}</td></tr>" for _ in range(12))
    seed = " ".join(k.f.word() for _ in range(12))
    return (f'{STYLE}<div class="pad"><h2>Wallet</h2><div class="mono small">0x{"".join(k.r.choice("0123456789abcdef") for _ in range(40))}</div>'
            f'<div class="muted">Recovery phrase: {pii(seed, "recovery_phrase")}</div><table><tr><th>Type</th><th>Amount</th>'
            f'<th>Tx</th><th>Date</th><th>Value</th></tr>{rows}</table></div>'), (1000, 680)


def crm(k):
    rows = []
    for _ in range(14):
        n = k.name()
        rows.append(f"<tr><td>{pii(n, 'name')}</td><td>{pii(k.f.company()[:20], 'organization', 'potentially_sensitive')}</td><td>{pii(k.phone(), 'phone')}</td>"
                    f"<td>{pii(k.email(n), 'email')}</td><td>{k.r.choice(['Lead', 'Qualified', 'Won', 'Lost'])}</td>"
                    f"<td>${num(k, 1000, 250000)}</td><td>{k.r.randint(1, 12)}/{k.r.randint(1, 28)}/26</td></tr>")
    return (f'{STYLE}<div class="pad"><h2>Contacts · {num(k, 100, 5000)}</h2><table><tr><th>Name</th><th>Company</th><th>Phone</th>'
            f'<th>Email</th><th>Stage</th><th>Deal</th><th>Last touch</th></tr>{"".join(rows)}</table></div>'), (1200, 700)


def gradebook(k):
    rows = []
    for _ in range(14):
        n = k.name()
        rows.append(f"<tr><td>{k.r.randint(10**6, 10**7)}</td><td>{pii(n, 'name')}</td>" +
                    "".join(f"<td>{k.r.randint(55, 100)}</td>" for _ in range(5)) +
                    f"<td>{k.r.choice(['A', 'A-', 'B+', 'B', 'C'])}</td><td>{k.r.randint(80, 100)}%</td></tr>")
    return (f'{STYLE}<div class="pad"><h2>BIO {k.r.randint(100, 499)} · Section {k.r.randint(1, 9)}</h2><table><tr><th>ID</th><th>Student</th>'
            f'<th>HW1</th><th>HW2</th><th>Quiz</th><th>Mid</th><th>Lab</th><th>Grade</th><th>Attend</th></tr>{"".join(rows)}</table></div>'), (1100, 660)


def hotel(k):
    n = k.name()
    return (f'{STYLE}<div class="pad"><h2>Reservation confirmed</h2><div class="grid">'
            f'<div><div class="lab">Guest</div>{pii(n, "name")}</div><div><div class="lab">Confirmation</div>{k.r.randint(10**8, 10**9)}</div>'
            f'<div><div class="lab">Check-in</div>{k.r.randint(1, 12)}/{k.r.randint(1, 28)}/27 · 3:00 PM</div><div><div class="lab">Check-out</div>{k.r.randint(1, 12)}/{k.r.randint(1, 28)}/27 · 11:00 AM</div>'
            f'<div><div class="lab">Room</div>{k.r.randint(2, 30)}{k.r.randint(10, 40)} · King · Floor {k.r.randint(2, 30)}</div><div><div class="lab">Rate</div>{k.price()}/night x {k.r.randint(1, 9)}</div>'
            f'<div><div class="lab">Phone</div>{pii(k.phone(), "phone")}</div><div><div class="lab">Email</div>{pii(k.email(n), "email")}</div>'
            f'<div><div class="lab">Card</div>{pii(k.card(), "credit_card")}</div><div><div class="lab">Expires</div>{pii(k.expiry(), "card_expiry")}</div>'
            f'<div><div class="lab">Loyalty #</div>{k.r.randint(10**8, 10**9)}</div><div><div class="lab">Taxes</div>{k.price()}</div></div>'
            f'<div class="muted">Front desk {pii("1-800-555-0177", "phone", "potentially_sensitive")} · Wi-Fi code: GUEST{k.r.randint(1000, 9999)}</div></div>'), (1000, 640)


def logs(k):
    lines = []
    for _ in range(18):
        lvl = k.r.choice(["INFO", "INFO", "WARN", "ERROR", "DEBUG"])
        msg = k.r.choice([
            f"GET /api/v2/orders/{k.r.randint(10**5, 10**6)} 200 {k.r.randint(3, 900)}ms",
            f"user={pii(k.email(), 'email')} login ok from {pii(ip(k), 'ip_address', 'potentially_sensitive')}",
            f"retry {k.r.randint(1, 5)}/5 job=reindex-{k.r.randint(100, 999)} shard={k.r.randint(0, 63)}",
            f"cache miss key=session:{''.join(k.r.choice('0123456789abcdef') for _ in range(12))} ttl={k.r.randint(60, 3600)}s",
            f"payment declined order={k.order()} code={k.r.randint(1000, 9999)}",
            f"heap {k.r.randint(100, 900)}MB/{k.r.randint(1, 4)}GB gc pause {k.r.randint(1, 90)}ms"])
        lines.append(f"2026-12-{k.r.randint(10, 28)}T{k.r.randint(0, 23):02d}:{k.r.randint(0, 59):02d}:{k.r.randint(0, 59):02d}.{k.r.randint(0, 999):03d}Z {lvl:5} [{k.r.choice(['api', 'worker', 'auth'])}-{k.r.randint(1, 9)}] {msg}")
    return f'{STYLE}<div class="mono small" style="padding:14px">{"<br>".join(lines)}</div>', (1200, 560)


def shipping(k):
    n = k.name()
    steps = "".join(f'<div class="frow"><div class="muted" style="width:170px">{k.r.choice(["Dec", "Jan"])} {k.r.randint(1, 28)}, {k.time()}</div>'
                    f'<div style="flex:1">{e}</div><div class="muted">{c}</div></div>'
                    for e, c in [("Delivered, front door", k.f.city()), ("Out for delivery", k.f.city()), ("Arrived at facility", k.f.city()),
                                 ("Departed facility", k.f.city()), ("In transit", k.f.city()), ("Label created", k.f.city())])
    return (f'{STYLE}<div class="pad"><h2>Tracking 9400 {k.r.randint(1000, 9999)} {k.r.randint(1000, 9999)} {k.r.randint(1000, 9999)} {k.r.randint(10, 99)}</h2>'
            f'<div class="muted">Weight {k.r.randint(1, 30)}.{k.r.randint(0, 9)} lb · {k.r.randint(5, 30)}x{k.r.randint(5, 30)}x{k.r.randint(2, 20)} in · Service: Ground</div>'
            f'{steps}<hr><b>Deliver to</b><div>{pii(n, "name")}</div><div>{pii(k.street(), "address")}</div><div>{pii(k.city_line(), "address")}</div></div>'), (1000, 640)


def invoices(k):
    rows = "".join(f"<tr><td>INV-{k.r.randint(2026000, 2026999)}</td><td>{pii(k.f.company()[:20], 'organization', 'potentially_sensitive')}</td>"
                   f"<td>{pii(k.name(), 'name')}</td><td>{k.r.randint(1, 12)}/{k.r.randint(1, 28)}/26</td><td>Net {k.r.choice([15, 30, 60])}</td>"
                   f"<td>${num(k, 100, 90000)}.{k.r.randint(0, 99):02d}</td><td>{k.r.choice(['Paid', 'Overdue', 'Draft'])}</td></tr>" for _ in range(14))
    return (f'{STYLE}<div class="pad"><h2>Invoices</h2><table><tr><th>Number</th><th>Client</th><th>Contact</th><th>Issued</th>'
            f'<th>Terms</th><th>Amount</th><th>Status</th></tr>{rows}</table></div>'), (1150, 660)


def filemanager(k):
    rows = "".join(f"<tr><td>{k.r.choice(['📄', '📁', '🖼'])} {k.r.choice(['Q', 'FY', 'v'])}{k.r.randint(1, 9)}_{k.f.word()}_{k.r.randint(2020, 2027)}"
                   f"{k.r.choice(['.pdf', '.xlsx', '.png', '.zip', ''])}</td><td>{k.r.randint(1, 12)}/{k.r.randint(1, 28)}/26 {k.time()}</td>"
                   f"<td>{k.r.randint(1, 999)} {k.r.choice(['KB', 'MB'])}</td><td>{k.r.choice(['PDF Document', 'Folder', 'PNG image', 'ZIP archive'])}</td></tr>"
                   for _ in range(18))
    return (f'{STYLE}<div class="pad"><div class="muted small">/Users/{pii(k.f.first_name().lower(), "name")}/Documents/Projects</div>'
            f'<table><tr><th>Name</th><th>Date Modified</th><th>Size</th><th>Kind</th></tr>{rows}</table></div>'), (1000, 680)


def router(k):
    rows = "".join(f"<tr><td>{pii(k.f.first_name(), 'name')}'s {k.r.choice(['iPhone', 'MacBook', 'iPad', 'Pixel'])}</td>"
                   f"<td>{pii(f'192.168.1.{k.r.randint(2, 254)}', 'ip_address', 'potentially_sensitive')}</td>"
                   f"<td>{':'.join(f'{k.r.randint(0, 255):02X}' for _ in range(6))}</td><td>{k.r.choice(['5 GHz', '2.4 GHz', 'Ethernet'])}</td>"
                   f"<td>-{k.r.randint(30, 80)} dBm</td><td>{k.r.randint(1, 900)} MB</td></tr>" for _ in range(10))
    return (f'{STYLE}<div class="pad"><h2>Connected devices</h2><div class="muted">Firmware {k.r.randint(1, 9)}.{k.r.randint(0, 9)}.{k.r.randint(10, 99)} · '
            f'Uptime {k.r.randint(1, 90)}d {k.r.randint(0, 23)}h · WAN {pii(ip(k), "ip_address", "potentially_sensitive")}</div>'
            f'<div>Wi-Fi password: {pii(k.password(), "password")}</div><table><tr><th>Device</th><th>IP</th><th>MAC</th><th>Band</th>'
            f'<th>Signal</th><th>Usage</th></tr>{rows}</table></div>'), (1050, 620)


def rides(k):
    rows = "".join(f'<div class="frow"><div style="width:150px">{k.r.choice(["Dec", "Nov"])} {k.r.randint(1, 30)} · {k.time()}</div>'
                   f'<div style="flex:1">{pii(k.street(), "address")} → {k.r.choice(["Airport Terminal 2", "Union Station", "Downtown Mall"])}</div>'
                   f'<div>{k.r.randint(1, 30)}.{k.r.randint(0, 9)} mi · {k.r.randint(5, 59)} min</div><div>{k.price()}</div>'
                   f'<div class="muted">★ {k.r.randint(3, 5)} · {pii(k.f.first_name(), "name")}</div></div>' for _ in range(10))
    return f'{STYLE}<div class="pad"><h2>Your trips</h2>{rows}</div>', (1100, 640)


def jobs(k):
    rows = "".join(f'<div class="tile" style="margin-bottom:8px"><b>{k.f.job()}</b> · {k.f.company()}<div class="muted small">'
                   f'{k.f.city()}, {k.f.state_abbr()} · ${k.r.randint(60, 250)}K–${k.r.randint(250, 400)}K · {k.r.randint(1, 30)}d ago · '
                   f'{k.r.randint(10, 900)} applicants · Req #{k.r.randint(10**5, 10**6)}</div></div>' for _ in range(8))
    n = k.name()
    return (f'{STYLE}<div class="row"><div class="main">{rows}</div><div class="side" style="width:280px"><b>{pii(n, "name")}</b>'
            f'<div class="small">{pii(k.email(n), "email")}</div><div class="small">{pii(k.phone(), "phone")}</div>'
            f'<div class="small muted">Resume_v{k.r.randint(2, 9)}_2026.pdf</div></div></div>'), (1100, 760)


def music(k):
    rows = "".join(f"<tr><td>{i}</td><td>{k.f.catch_phrase()[:28]}</td><td>{k.f.last_name()} {k.r.choice(['Trio', 'Band', 'Collective', ''])}</td>"
                   f"<td>{k.r.randint(1, 5)}:{k.r.randint(0, 59):02d}</td><td>{num(k, 1000, 99999999)}</td></tr>" for i in range(1, 17))
    return (f'{STYLE}<div class="pad"><h2>Liked songs · {pii(k.name(), "name")}</h2><div class="muted">{k.r.randint(100, 2000)} songs, '
            f'{k.r.randint(5, 90)} hr {k.r.randint(0, 59)} min</div><table><tr><th>#</th><th>Title</th><th>Artist</th><th>Time</th><th>Plays</th></tr>{rows}</table></div>'), (1000, 700)


def history(k):
    sites = ["github.com/acme/api/pull/", "docs.python.org/3/library/", "news.ycombinator.com/item?id=", "youtube.com/watch?v=",
             "stackoverflow.com/questions/", "maps.google.com/@37.77,-122.41,", "amazon.com/dp/B0", "reddit.com/r/macapps/comments/"]
    rows = "".join(f'<div class="frow small"><div class="muted" style="width:80px">{k.time()}</div><div style="flex:1">{k.f.sentence(nb_words=6)[:-1]}</div>'
                   f'<div class="muted">{k.r.choice(sites)}{"".join(k.r.choice("abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ0123456789") for _ in range(k.r.randint(6, 11)))}</div></div>'
                   for _ in range(18))
    return f'{STYLE}<div class="pad"><h2>History · Today</h2>{rows}</div>', (1100, 700)


def cloud(k):
    acct = str(k.r.randint(10**11, 10**12 - 1))
    rows = "".join(f"<tr><td>i-{''.join(k.r.choice('0123456789abcdef') for _ in range(17))}</td><td>{k.r.choice(['t3.micro', 'm5.large', 'c6g.xlarge'])}</td>"
                   f"<td>{k.r.choice(['running', 'stopped'])}</td><td>us-east-{k.r.randint(1, 2)}{k.r.choice('abc')}</td>"
                   f"<td>{pii(ip(k), 'ip_address', 'potentially_sensitive')}</td><td>{k.r.randint(1, 99)}%</td></tr>" for _ in range(10))
    return (f'{STYLE}<div class="pad"><div class="muted small">Account {acct} · {pii(k.email(), "email")} · arn:aws:iam::{acct}:role/deploy-{k.r.randint(1, 9)}</div>'
            f'<h2>Instances ({k.r.randint(10, 90)})</h2><table><tr><th>Instance ID</th><th>Type</th><th>State</th><th>AZ</th><th>Private IP</th><th>CPU</th></tr>{rows}</table>'
            f'<div class="mono small">aws_access_key_id = {pii("AKIA" + "".join(k.r.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567") for _ in range(16)), "aws_access_key")}</div></div>'), (1150, 640)


def w2(k):
    n = k.name()
    box = lambda lab, val: f'<div class="tile small"><div class="muted">{lab}</div>{val}</div>'
    cells = [box("a Employee's SSN", pii(k.f.ssn(), "ssn")), box("b EIN", f"{k.r.randint(10, 99)}-{k.r.randint(10**6, 10**7 - 1)}"),
             box("1 Wages", f"{num(k, 30000, 250000)}.00"), box("2 Federal tax", f"{num(k, 3000, 50000)}.00"),
             box("3 SS wages", f"{num(k, 30000, 160000)}.00"), box("4 SS tax", f"{num(k, 1000, 9000)}.00"),
             box("5 Medicare wages", f"{num(k, 30000, 250000)}.00"), box("6 Medicare tax", f"{num(k, 400, 4000)}.00"),
             box("c Employer", f"{k.f.company()}<br>{k.f.city()}, {k.f.state_abbr()}"),
             box("e Employee", f"{pii(n, 'name')}<br>{pii(k.street(), 'address')}<br>{pii(k.city_line(), 'address')}"),
             box("12a Code D", f"{num(k, 1000, 22000)}.00"), box("16 State wages", f"{num(k, 30000, 250000)}.00")]
    return f'{STYLE}<div class="pad"><h2>Form W-2 Wage and Tax Statement 2026</h2><div class="grid">{"".join(cells)}</div></div>', (1000, 700)


def pharmacy(k):
    n = k.name()
    rows = "".join(f"<tr><td>Rx {k.r.randint(10**6, 10**7)}</td><td>{k.r.choice(['Lisinopril', 'Metformin', 'Atorvastatin', 'Amoxicillin', 'Sertraline'])} "
                   f"{k.r.choice([5, 10, 20, 40, 500])} mg</td><td>{k.r.randint(30, 90)} tabs</td><td>{k.r.randint(0, 5)} refills</td>"
                   f"<td>{k.r.randint(1, 12)}/{k.r.randint(1, 28)}/26</td><td>{k.price()}</td></tr>" for _ in range(8))
    return (f'{STYLE}<div class="pad"><h2>Prescriptions</h2><div class="grid"><div>Patient: {pii(n, "name")}</div><div>DOB {pii(k.dob(), "date_of_birth")}</div>'
            f'<div>Phone {pii(k.phone(), "phone")}</div><div>Insurance ID {pii("W" + str(k.r.randint(10**8, 10**9)), "id_number")}</div>'
            f'<div>Prescriber: Dr. {pii(k.f.last_name(), "name")}</div><div>Store #{k.r.randint(1000, 9999)}</div></div>'
            f'<table><tr><th>Rx</th><th>Drug</th><th>Qty</th><th>Refills</th><th>Filled</th><th>Copay</th></tr>{rows}</table></div>'), (1000, 640)


def pwmanager(k):
    rows = "".join(f'<div class="frow"><div style="width:160px"><b>{site}</b></div><div style="flex:1">{pii(k.email(), "email")}</div>'
                   f'<div class="mono">{pii(k.password(), "password") if k.r.random() < 0.4 else "••••••••••"}</div>'
                   f'<div class="muted small">Edited {k.r.randint(1, 30)}d ago · {k.r.choice(["Strong", "Weak", "Reused"])}</div></div>'
                   for site in k.r.sample(["GitHub", "Netflix", "Chase", "Gmail", "Slack", "Figma", "Notion", "Amazon", "Dropbox", "Steam"], 9))
    return f'{STYLE}<div class="pad"><h2>Vault · {k.r.randint(50, 400)} items</h2>{rows}</div>', (1100, 600)


def slug(k, n):
    return "".join(k.r.choice("abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ0123456789") for _ in range(n))


def linkchat(k):
    people = [k.name() for _ in range(3)]
    links = [f"https://youtu.be/{slug(k, 11)}", f"https://github.com/acme/web/pull/{k.r.randint(100, 9999)}",
             f"https://docs.google.com/document/d/{slug(k, 30)}/edit", f"https://www.figma.com/file/{slug(k, 22)}/Onboarding-v{k.r.randint(2, 9)}",
             f"https://bit.ly/{slug(k, 7)}", f"https://zoom.us/j/{k.r.randint(10**9, 10**10)}", f"https://loom.com/share/{slug(k, 32)}"]
    rows = "".join(f'<div class="msg"><div class="av">{k.initials(people[i % 3])}</div><div><b>{pii(people[i % 3], "name")}</b> '
                   f'<span class="muted">{k.time()}</span><div>{k.r.choice(["check this", "here you go", "notes:", "recording", "ptal"])} '
                   f'<span style="color:#4f8cf7">{l}</span></div></div></div>' for i, l in enumerate(links))
    return f'{STYLE}<div class="pad">{rows}</div>', (1000, 640)


def apidocs(k):
    return (f'{STYLE}<div class="pad"><h2>Authentication</h2><p>Send your key in the Authorization header. Keys look like '
            f'<code>sk_live_...</code>; test keys start with <code>sk_test_</code>. Rate limit: {k.r.randint(50, 500)} req/min.</p>'
            f'<div class="mono small">curl https://api.example.com/v1/charges \\<br>  -H "Authorization: Bearer {pii(key(k, "sk_live_", 28), "api_key")}" \\<br>'
            f'  -d amount={k.r.randint(100, 9999)} -d currency=usd -d customer=cus_{slug(k, 14)}</div>'
            f'<table><tr><th>Param</th><th>Type</th><th>Example</th></tr>' +
            "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in [
                ("id", "string", f"ch_{slug(k, 24)}"), ("amount", "integer", str(k.r.randint(100, 9999))), ("created", "timestamp", str(k.r.randint(1600000000, 1800000000))),
                ("idempotency_key", "uuid", f"{slug(k, 8).lower()}-{slug(k, 4).lower()}-4{slug(k, 3).lower()}"), ("version", "date", "2026-11-01")]) +
            '</table></div>'), (1050, 620)


def prreview(k):
    a, b = k.name(), k.name()
    diff = "<br>".join([f"@@ -{k.r.randint(10, 300)},7 +{k.r.randint(10, 300)},9 @@ def refresh_token(session):",
                        "-    ttl = 3600", f"+    ttl = int(os.environ.get('TOKEN_TTL', {k.r.randint(600, 7200)}))",
                        f"+    log.info('refresh sid=%s', session.id[:{k.r.randint(6, 12)}])", f"     return sign(session, alg='HS256', kid='{slug(k, 10)}')"])
    return (f'{STYLE}<div class="pad"><h2>Use env TTL for tokens #{k.r.randint(100, 9999)}</h2><div class="muted">{pii(a, "name")} wants to merge '
            f'{k.r.randint(1, 9)} commits into main from feat/ttl-{k.r.randint(10, 99)} · +{k.r.randint(5, 300)} −{k.r.randint(1, 90)}</div>'
            f'<div class="mono small" style="margin:10px 0">{diff}</div><div class="msg"><div class="av">{k.initials(b)}</div><div><b>{pii(b, "name")}</b> '
            f'<span class="muted">{k.r.randint(1, 23)}h ago</span><div>Can we cap this at 7200? See commit {"".join(k.r.choice("0123456789abcdef") for _ in range(7))}.</div></div></div></div>'), (1050, 600)


def backupcodes(k):
    codes = "".join(f'<div class="mono">{pii(f"{k.r.randint(1000, 9999)}-{k.r.randint(1000, 9999)}", "access_code")}</div>' for _ in range(10))
    return (f'{STYLE}<div class="pad"><h2>Two-factor backup codes</h2><div class="muted">For {pii(k.email(), "email")} · generated {k.r.randint(1, 12)}/{k.r.randint(1, 28)}/26</div>'
            f'<div class="grid">{codes}</div><div class="muted small">Each code works once. Keep them somewhere safe. Version {k.r.randint(1, 9)}.{k.r.randint(0, 9)}</div></div>'), (800, 560)


def sessions(k):
    rows = "".join(f'<div class="frow"><div style="width:200px"><b>{k.r.choice(["Chrome on macOS", "Safari on iPhone", "Firefox on Windows", "App on Android"])}</b></div>'
                   f'<div style="flex:1">{pii(ip(k), "ip_address", "potentially_sensitive")} · {k.f.city()}, {k.f.country_code()}</div>'
                   f'<div class="muted">{k.r.choice(["Active now", f"{k.r.randint(1, 59)} min ago", f"{k.r.randint(1, 30)} days ago"])}</div>'
                   f'<div class="muted small">Session {slug(k, 8)}</div></div>' for _ in range(9))
    return f'{STYLE}<div class="pad"><h2>Where you are signed in</h2><div class="muted">{pii(k.name(), "name")}</div>{rows}</div>', (1050, 600)


def search(k):
    rows = "".join(f'<div style="margin-bottom:12px"><div class="small muted">https://{d}/{k.f.uri_path()}/{slug(k, k.r.randint(6, 12))}</div>'
                   f'<div style="color:#4f8cf7">{k.f.catch_phrase()}</div><div class="small">{k.f.sentence(nb_words=16)}</div></div>'
                   for d in k.r.sample(["medium.com", "dev.to", "stackoverflow.com", "github.com", "reddit.com", "arxiv.org", "nytimes.com", "wikipedia.org"], 7))
    return f'{STYLE}<div class="pad"><div class="tile">{k.f.word()} {k.f.word()} benchmark</div><div class="muted small">About {num(k, 10**5, 10**8)} results</div>{rows}</div>', (1000, 760)


def bookmarks(k):
    rows = "".join(f"<tr><td>{k.f.catch_phrase()[:30]}</td><td>https://{k.f.domain_name()}/{slug(k, k.r.randint(5, 14))}</td>"
                   f"<td>{k.r.choice(['Reading', 'Work', 'Recipes', 'Travel'])}</td><td>{k.r.randint(1, 12)}/{k.r.randint(1, 28)}/26</td></tr>" for _ in range(16))
    return f'{STYLE}<div class="pad"><h2>Bookmarks</h2><table><tr><th>Title</th><th>URL</th><th>Folder</th><th>Added</th></tr>{rows}</table></div>', (1100, 640)


def shortener(k):
    rows = "".join(f"<tr><td>sho.rt/{slug(k, 7)}</td><td>https://{k.f.domain_name()}/{k.f.uri_path()}?utm_source={k.f.word()}&amp;utm_id={slug(k, 8)}</td>"
                   f"<td>{num(k, 1, 90000)}</td><td>{k.r.randint(1, 99)}%</td><td>{k.r.randint(1, 12)}/{k.r.randint(1, 28)}</td></tr>" for _ in range(14))
    return (f'{STYLE}<div class="pad"><h2>Links · {pii(k.email(), "email")}</h2><table><tr><th>Short</th><th>Destination</th><th>Clicks</th>'
            f'<th>CTR</th><th>Created</th></tr>{rows}</table></div>'), (1200, 620)


def newsletter(k):
    n = k.name()
    items = "".join(f'<p><b>{k.f.catch_phrase()}</b><br>{k.f.paragraph(nb_sentences=2)} <span style="color:#4f8cf7">'
                    f'https://news.example.com/r/{slug(k, 10)}?u={slug(k, 12)}</span></p>' for _ in range(4))
    return (f'{STYLE}<div class="pad serif"><div class="muted small">To: {pii(k.email(n), "email")}</div><h2>The Weekly Diff #{k.r.randint(10, 300)}</h2>'
            f'<p>Hi {pii(n.split()[0], "name")},</p>{items}<div class="muted small">Unsubscribe: https://news.example.com/u/{slug(k, 24)}</div></div>'), (900, 760)


def linkbio(k):
    n = k.name()
    rows = "".join(f'<div class="tile" style="text-align:center;margin:6px 0">{t} · {u}</div>' for t, u in [
        ("Portfolio", f"{n.split()[0].lower()}{k.r.randint(1, 99)}.dev"), ("YouTube", f"youtube.com/@{slug(k, 9)}"),
        ("Newsletter", f"substack.com/@{slug(k, 8).lower()}"), ("Shop", f"shop.example.com/c/{slug(k, 10)}"),
        ("Calendly", f"calendly.com/{slug(k, 6).lower()}/30min"), ("Spotify", f"open.spotify.com/playlist/{slug(k, 22)}")])
    return (f'{STYLE}<div class="pad" style="max-width:520px;margin:auto;text-align:center"><div class="av big" style="margin:auto">{k.initials(n)}</div>'
            f'<h2>{pii(n, "name")}</h2><div class="muted">{k.f.job()} · {num(k, 1000, 900000)} followers</div>{rows}</div>'), (700, 760)


def contacts(k):
    rows = []
    for letter in sorted(k.r.sample("ABCDEFGHJKLMNPRSTW", 5)):
        rows.append(f'<div class="muted small" style="margin-top:6px">{letter}</div>')
        for _ in range(3):
            n = k.name()
            rows.append(f'<div class="frow small"><div class="av">{k.initials(n)}</div><div style="flex:1">{pii(n, "name")}</div>'
                        f'<div>{pii(k.phone(), "phone")}</div><div class="muted">{k.r.choice(["mobile", "work", "home"])}</div></div>')
    return f'{STYLE}<div class="pad">{"".join(rows)}</div>', (800, 760)


def sms(k):
    rows = "".join(f'<div class="frow small"><div class="av">{k.initials(n)}</div><div style="flex:1"><b>{pii(n, "name")}</b><br>'
                   f'<span class="muted">{msg}</span></div><div class="muted">{k.time()}</div></div>'
                   for n, msg in [(k.name(), k.r.choice([f"Your code is {pii(k.r.randint(100000, 999999), 'access_code')}", "omw! 5 min", f"lol {k.r.choice(EMOJI)}",
                                                        f"Table for {k.r.randint(2, 8)} at {k.time()}", "can u call me", f"Order {k.order()} is ready"]))
                                  for _ in range(9)])
    return f'{STYLE}<div class="pad"><h2>Messages</h2>{rows}</div>', (760, 720)


def videocall(k):
    tiles = "".join(f'<div class="tile" style="height:120px;display:flex;align-items:flex-end;justify-content:space-between">'
                    f'<span>{pii(k.name(), "name")}</span><span class="muted small">{k.r.choice(["🎤", "🔇"])}</span></div>' for _ in range(9))
    return (f'{STYLE}<div class="pad"><div class="muted small">Weekly sync · {k.r.randint(10, 59)}:{k.r.randint(10, 59)} · Meeting ID {k.r.randint(100, 999)} '
            f'{k.r.randint(100, 999)} {k.r.randint(1000, 9999)} · {k.r.randint(3, 40)} participants</div>'
            f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px">{tiles}</div></div>'), (1000, 520)


def weather(k):
    days = "".join(f'<div class="tile small" style="text-align:center">{d}<div class="big">{k.r.randint(20, 95)}°</div>{k.r.randint(10, 70)}° · '
                   f'{k.r.randint(0, 100)}%</div>' for d in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
    hours = "".join(f'<td>{h}<br>{k.r.randint(30, 90)}°<br>{k.r.randint(0, 40)} mph</td>' for h in ["6AM", "9AM", "12PM", "3PM", "6PM", "9PM", "12AM"])
    return (f'{STYLE}<div class="pad"><h2>{k.f.city()} · {k.r.randint(20, 95)}°F</h2><div class="muted">Feels like {k.r.randint(20, 95)}° · '
            f'Humidity {k.r.randint(10, 99)}% · UV {k.r.randint(0, 11)} · AQI {k.r.randint(5, 180)} · {k.r.randint(28, 31)}.{k.r.randint(10, 99)} inHg</div>'
            f'<div class="tiles">{days}</div><table><tr>{hours}</tr></table></div>'), (1000, 520)


def directions(k):
    steps = "".join(f'<div class="frow small"><div style="width:40px">{i}</div><div style="flex:1">{k.r.choice(["Turn left onto", "Turn right onto", "Continue on", "Take exit"])} '
                    f'{k.r.choice([f"I-{k.r.randint(5, 95)} N", f"{k.f.street_name()}", f"US-{k.r.randint(1, 99)}", f"Exit {k.r.randint(1, 99)}{k.r.choice(['A', 'B', ''])}"])}</div>'
                    f'<div class="muted">{k.r.randint(1, 30)}.{k.r.randint(0, 9)} mi</div></div>' for i in range(1, 11))
    return (f'{STYLE}<div class="pad"><h2>{k.r.randint(10, 90)} min ({k.r.randint(5, 70)}.{k.r.randint(0, 9)} mi)</h2>'
            f'<div class="muted">From {pii(k.street(), "address")} to {k.f.city()} Airport · via I-{k.r.randint(5, 95)}</div>{steps}</div>'), (900, 620)


def thread(k):
    people = [k.name() for _ in range(3)]
    msgs = []
    for i in range(4):
        a, b = people[i % 3], people[(i + 1) % 3]
        msgs.append(f'<div class="small" style="border-left:3px solid var(--line);padding-left:10px;margin:8px 0">'
                    f'<div class="muted">On {k.r.choice(["Mon", "Tue", "Wed"])}, Dec {k.r.randint(1, 28)}, 2026 at {k.time()} {pii(a, "name")} '
                    f'&lt;{pii(k.email(a), "email")}&gt; wrote:</div><div>{k.f.paragraph(nb_sentences=2)}</div>'
                    f'<div class="muted">-- <br>{pii(a, "name")} | {k.f.job()} | {pii(k.phone(), "phone")}</div></div>')
    return f'{STYLE}<div class="pad"><h2>Re: Re: Fwd: Q1 planning</h2>{"".join(msgs)}</div>', (1000, 780)


def delivery(k):
    n = k.name()
    items = "".join(f'<div class="frow small"><div style="flex:1">{k.r.randint(1, 3)}x {k.r.choice(["Pad Thai", "Burrito Bowl", "Margherita", "Ramen", "Caesar Salad"])} '
                    f'<span class="muted">({k.r.choice(["no onions", "extra spicy", "large", "gluten free"])})</span></div><div>{k.price()}</div></div>' for _ in range(6))
    return (f'{STYLE}<div class="pad"><h2>Order #{k.r.randint(1000, 9999)} · Arriving {k.time()}</h2><div class="muted">Driver {pii(k.f.first_name(), "name")} · '
            f'{k.r.choice(["Toyota Prius", "Honda Civic"])} · {"".join(k.r.choice("ABCDEFGHJKLMNPRSTUVWXYZ0123456789") for _ in range(7))} · ★ 4.{k.r.randint(5, 9)}</div>'
            f'{items}<hr><div class="frow small"><div style="flex:1">Subtotal · Fees · Tip {k.r.randint(10, 25)}%</div><div>{k.price()}</div></div>'
            f'<b>Deliver to</b><div>{pii(n, "name")} · {pii(k.street(), "address")}, Apt {k.r.randint(1, 30)}{k.r.choice("ABCD")}</div>'
            f'<div class="muted small">Gate code {pii(k.r.randint(1000, 9999), "access_code")} · leave at door</div></div>'), (900, 700)


def realestate(k):
    facts = "".join(f'<div class="tile small"><div class="muted">{a}</div>{b}</div>' for a, b in [
        ("Price", f"${num(k, 300000, 2900000)}"), ("Beds", k.r.randint(1, 6)), ("Baths", f"{k.r.randint(1, 4)}.{k.r.choice([0, 5])}"),
        ("Sq ft", num(k, 600, 5000)), ("Lot", f"{k.r.randint(1, 9)}.{k.r.randint(10, 99)} acres"), ("Built", k.r.randint(1920, 2024)),
        ("HOA", f"${k.r.randint(0, 900)}/mo"), ("MLS #", k.r.randint(10**7, 10**8))])
    return (f'{STYLE}<div class="pad"><h2>{k.f.street_address()}, {k.f.city()}</h2><div class="grid">{facts}</div>'
            f'<div>Listed by {pii(k.name(), "name")} · {k.f.company()} Realty · {pii(k.phone(), "phone")}</div>'
            f'<p class="small">{k.f.paragraph(nb_sentences=4)}</p></div>'), (1000, 660)


def tickets(k):
    n = k.name()
    rows = "".join(f'<div class="tile small" style="margin-bottom:8px"><b>{k.f.catch_phrase()} Tour</b> · {k.f.city()} Arena<div>'
                   f'Sec {k.r.randint(100, 330)} · Row {k.r.choice("ABCDEFGHJK")}{k.r.randint(1, 30)} · Seat {k.r.randint(1, 30)} · Gate {k.r.choice("ABCD")}</div>'
                   f'<div class="muted">{k.r.choice(["Sat", "Fri"])} {k.r.randint(1, 12)}/{k.r.randint(1, 28)}/27 · Doors {k.time()} · Barcode {k.r.randint(10**11, 10**12)}</div></div>'
                   for _ in range(4))
    return f'{STYLE}<div class="pad"><h2>My tickets · {pii(n, "name")}</h2>{rows}</div>', (900, 680)


def timesheet(k):
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    rows = "".join(f"<tr><td>{p}</td>" + "".join(f"<td>{k.r.randint(0, 9)}.{k.r.choice([0, 25, 5, 75])}</td>" for _ in days) +
                   f"<td>{k.r.randint(10, 45)}.{k.r.choice([0, 5])}</td></tr>" for p in [f"PRJ-{k.r.randint(100, 999)} {k.f.bs()[:20]}" for _ in range(8)])
    return (f'{STYLE}<div class="pad"><h2>Timesheet · {pii(k.name(), "name")} · Week {k.r.randint(1, 52)}</h2><div class="muted">Employee #{k.r.randint(10**4, 10**5)} · '
            f'Approver {pii(k.name(), "name")}</div><table><tr><th>Project</th>{"".join(f"<th>{d}</th>" for d in days)}<th>Total</th></tr>{rows}</table></div>'), (1100, 560)


def compare(k):
    specs = ["Price", "Display", "Chip", "Memory", "Storage", "Battery", "Weight", "Camera", "Ports", "Colors", "Warranty", "Rating"]
    cols = [f"{k.f.word().title()} {k.r.randint(2, 15)} {k.r.choice(['Pro', 'Max', 'Air', 'Lite'])}" for _ in range(3)]
    rows = "".join(f"<tr><td>{sp}</td>" + "".join(f"<td>{k.r.choice([k.price(), f'{k.r.randint(6, 17)}.{k.r.randint(0, 9)} in', f'{k.r.randint(4, 64)} GB', f'{k.r.randint(8, 30)} hr', f'{k.r.randint(1, 5)}.{k.r.randint(0, 9)} lb', f'{k.r.randint(12, 48)} MP', 'USB-C x2', f'{k.r.randint(1, 3)} yr', f'★ {k.r.randint(3, 4)}.{k.r.randint(0, 9)}'])}</td>" for _ in cols) + "</tr>" for sp in specs)
    return f'{STYLE}<div class="pad"><h2>Compare</h2><table><tr><th></th>{"".join(f"<th>{c}</th>" for c in cols)}</tr>{rows}</table></div>', (1000, 600)


def nutrition(k):
    rows = "".join(f'<div class="frow small" style="padding:3px 0;border-bottom:1px solid var(--line)"><div style="flex:1"><b>{a}</b> {k.r.randint(0, 40)}{u}</div><div>{k.r.randint(0, 60)}%</div></div>'
                   for a, u in [("Total Fat", "g"), ("Saturated Fat", "g"), ("Trans Fat", "g"), ("Cholesterol", "mg"), ("Sodium", "mg"), ("Total Carbohydrate", "g"),
                                ("Dietary Fiber", "g"), ("Total Sugars", "g"), ("Protein", "g"), ("Vitamin D", "mcg"), ("Calcium", "mg"), ("Iron", "mg"), ("Potassium", "mg")])
    return (f'{STYLE}<div class="pad" style="max-width:420px"><h2>Nutrition Facts</h2><div>{k.r.randint(2, 12)} servings per container</div><div><b>Serving size</b> '
            f'1 cup ({k.r.randint(30, 250)}g)</div><div class="big">Calories {k.r.randint(50, 600)}</div>{rows}<div class="muted small">Lot {k.r.randint(10**5, 10**6)} · Best by {k.r.randint(1, 12)}/{k.r.randint(1, 28)}/27</div></div>'), (520, 760)


def carlisting(k):
    facts = "".join(f'<div class="tile small"><div class="muted">{a}</div>{b}</div>' for a, b in [
        ("Mileage", f"{num(k, 1000, 150000)} mi"), ("Engine", f"{k.r.randint(1, 5)}.{k.r.randint(0, 9)}L V{k.r.choice([4, 6, 8])}"), ("Drive", k.r.choice(["AWD", "FWD", "RWD"])),
        ("MPG", f"{k.r.randint(15, 40)} city / {k.r.randint(20, 50)} hwy"), ("Exterior", k.r.choice(["Black", "White", "Silver", "Blue"])), ("Interior", "Gray"),
        ("VIN", "".join(k.r.choice("ABCDEFGHJKLMNPRSTUVWXYZ0123456789") for _ in range(17))), ("Stock #", f"P{k.r.randint(1000, 9999)}")])
    return (f'{STYLE}<div class="pad"><h2>{k.r.randint(2015, 2026)} {k.r.choice(["Honda Accord", "Ford F-150", "Tesla Model 3", "Subaru Outback"])} · ${num(k, 9000, 70000)}</h2>'
            f'<div class="grid">{facts}</div><div>Seller: {pii(k.name(), "name")} · {pii(k.phone(), "phone")}</div></div>'), (1000, 560)


def seatmap(k):
    rows = "".join(f'<div class="mono small">{r:>2} ' + " ".join(k.r.choice(["[ ]", "[X]", "[X]"]) for _ in range(3)) + "   " +
                   " ".join(k.r.choice(["[ ]", "[X]"]) for _ in range(3)) + f'  {k.r.choice(["", "Exit", "$" + str(k.r.randint(20, 90))])}</div>' for r in range(1, 19))
    return (f'{STYLE}<div class="pad"><h2>Choose seats · {k.r.choice(["UA", "DL"])} {k.r.randint(100, 2999)}</h2><div class="muted">'
            f'{pii(k.name(), "name")} · Seat {k.r.randint(1, 30)}{k.r.choice("ABCDEF")} · Zone {k.r.randint(1, 6)}</div>{rows}</div>'), (700, 760)


def settingsdense(k):
    rows = "".join(f'<div class="frow small"><div style="flex:1">{a}</div><div class="muted">{b}</div></div>' for a, b in [
        ("Wi-Fi", f"Home-{k.r.randint(100, 999)}"), ("Bluetooth", "On"), ("Battery", f"{k.r.randint(5, 100)}%"), ("Display", "Auto"), ("Sound", f"{k.r.randint(0, 100)}%"),
        ("Focus", "Off"), ("Screen Time", f"{k.r.randint(1, 9)}h {k.r.randint(0, 59)}m"), ("General", ""), ("Storage", f"{k.r.randint(10, 990)} GB of 1 TB"),
        ("Software Update", f"{k.r.randint(14, 26)}.{k.r.randint(0, 6)}"), ("Model", f"Mac{k.r.randint(13, 16)},{k.r.randint(1, 9)}"),
        ("Serial Number", "".join(k.r.choice("ABCDEFGHJKLMNPQRSTUVWXYZ0123456789") for _ in range(10))), ("Apple Account", pii(k.email(), "email"))])
    return f'{STYLE}<div class="pad" style="max-width:640px"><h2>{pii(k.name(), "name")}</h2>{rows}</div>', (700, 680)


def roster(k):
    rows = "".join(f"<tr><td>#{k.r.randint(0, 99)}</td><td>{pii(k.name(), 'name')}</td><td>{k.r.choice(['G', 'F', 'C', 'PG', 'SF'])}</td>"
                   f"<td>{k.r.randint(5, 7)}'{k.r.randint(0, 11)}\"</td><td>{k.r.randint(160, 260)} lb</td><td>{k.r.choice(['Fr', 'So', 'Jr', 'Sr'])}</td>"
                   f"<td>{k.f.city()}, {k.f.state_abbr()}</td></tr>" for _ in range(14))
    return (f'{STYLE}<div class="pad"><h2>{k.r.choice(["Hawks", "Owls", "Comets"])} Roster 2026–27</h2><table><tr><th>No</th><th>Name</th><th>Pos</th>'
            f'<th>Ht</th><th>Wt</th><th>Yr</th><th>Hometown</th></tr>{rows}</table></div>'), (1000, 640)


def directory(k):
    rows = "".join(f'<div class="frow small"><div class="av">{k.initials(n)}</div><div style="flex:1"><b>{pii(n, "name")}</b><br><span class="muted">{k.f.job()}</span></div>'
                   f'<div>{k.r.choice(["Engineering", "Sales", "Design", "Finance", "Legal"])}</div><div>{pii(k.email(n), "email")}</div>'
                   f'<div class="muted">x{k.r.randint(1000, 9999)}</div></div>' for n in [k.name() for _ in range(9)])
    return f'{STYLE}<div class="pad"><h2>People · {num(k, 100, 4000)}</h2>{rows}</div>', (1100, 720)


def conference(k):
    rows = "".join(f'<div class="frow small"><div style="width:110px">{k.time()}</div><div style="flex:1"><b>{k.f.catch_phrase()}</b><br>'
                   f'<span class="muted">{k.r.choice(["Hall A", "Room 204", "Main Stage", "Workshop 3"])} · {k.r.choice(["Keynote", "Talk", "Panel", "Lab"])}</span></div>'
                   f'<div>{pii(k.f.first_name() + " " + k.f.last_name(), "name")}, {pii(k.f.company(), "organization", "potentially_sensitive")}</div></div>' for _ in range(9))
    return f'{STYLE}<div class="pad"><h2>Day {k.r.randint(1, 3)} · Schedule</h2>{rows}</div>', (1100, 720)


def leaderboard(k):
    rows = "".join(f"<tr><td>{i}</td><td>{pii(k.name(), 'name')}</td><td>{k.r.choice(['West', 'East', 'Central'])}</td><td>${num(k, 10000, 900000)}</td>"
                   f"<td>{k.r.randint(1, 90)}</td><td>{k.r.randint(10, 160)}%</td><td>{k.r.choice(['▲', '▼', '–'])}{k.r.randint(0, 5)}</td></tr>" for i in range(1, 15))
    return (f'{STYLE}<div class="pad"><h2>Q4 Leaderboard</h2><table><tr><th>Rank</th><th>Rep</th><th>Region</th><th>Revenue</th><th>Deals</th>'
            f'<th>Quota</th><th>Move</th></tr>{rows}</table></div>'), (1000, 640)


def members(k):
    rows = "".join(f'<div class="frow small"><div class="av">{k.initials(n)}</div><div style="flex:1">{pii(n, "name")} <span class="muted">'
                   f'{k.r.choice(["Admin", "Owner", "", "", "Guest"])}</span></div><div class="muted">{k.r.choice(["Active", "Away", f"{k.r.randint(1, 59)}m"])}</div></div>'
                   for n in [k.name() for _ in range(14)])
    return f'{STYLE}<div class="pad" style="max-width:520px"><h2>Members · {k.r.randint(14, 900)}</h2>{rows}</div>', (600, 760)


def bankstatement(k):
    n = k.name()
    rows = "".join(f'<div class="frow small mono"><div style="width:70px">{k.r.randint(1, 12):02d}/{k.r.randint(1, 28):02d}</div><div style="flex:1">'
                   f'{k.r.choice(["CHECKCARD", "ONLINE TRANSFER", "DIRECT DEP", "ZELLE TO", "ATM WITHDRAWAL"])} {k.f.company().upper()[:16]} {k.r.randint(10**5, 10**6)}</div>'
                   f'<div>{k.r.choice(["-", ""])}{num(k, 1, 4000)}.{k.r.randint(0, 99):02d}</div></div>' for _ in range(16))
    return (f'{STYLE}<div class="pad"><b>STATEMENT</b> · Period {k.r.randint(1, 12)}/01/26 – {k.r.randint(1, 12)}/28/26<div>{pii(n.upper(), "name")}</div>'
            f'<div>{pii(k.street().upper(), "address")}</div><div>{pii(k.city_line().upper(), "address")}</div>'
            f'<div class="mono">Account number {pii(str(k.r.randint(10**9, 10**12)), "bank_account")}</div>{rows}</div>'), (900, 780)


def emr(k):
    n = k.name()
    notes = k.f.paragraph(nb_sentences=3)
    return (f'{STYLE}<div class="pad"><h2>Visit note</h2><div class="grid"><div>Patient: {pii(n, "name")}</div><div>Sex: {k.r.choice(["F", "M"])} · Age {k.r.randint(18, 90)}</div>'
            f'<div>DOB: {pii(k.dob(), "date_of_birth")}</div><div>MRN: {pii(str(k.r.randint(10**6, 10**8)), "id_number")}</div>'
            f'<div>BP {k.r.randint(100, 160)}/{k.r.randint(60, 100)} · HR {k.r.randint(50, 110)} · T {k.r.randint(97, 101)}.{k.r.randint(0, 9)}°F</div>'
            f'<div>ICD-10: {k.r.choice("EIJKM")}{k.r.randint(10, 99)}.{k.r.randint(0, 9)}</div><div>Emergency contact: {pii(k.name(), "name")}</div>'
            f'<div>{pii(k.phone(), "phone")}</div></div><p class="small">{notes}</p></div>'), (1000, 600)


def school(k):
    n = k.name()
    rows = "".join(f"<tr><td>{c}</td><td>{k.r.choice(['A', 'A-', 'B+', 'B', 'B-', 'C+'])}</td><td>{k.r.randint(70, 100)}%</td><td>{k.r.randint(0, 5)}</td>"
                   f"<td>Rm {k.r.randint(100, 330)}</td><td>{k.f.last_name()}</td></tr>" for c in ["Algebra II", "Biology", "English 10", "US History", "Spanish II", "PE", "Art"])
    return (f'{STYLE}<div class="pad"><h2>Report card · {pii(n, "name")}</h2><div class="muted">Student ID {pii(str(k.r.randint(10**5, 10**7)), "id_number")} · '
            f'Grade {k.r.randint(9, 12)} · Homeroom {k.r.randint(100, 330)}</div><table><tr><th>Course</th><th>Grade</th><th>Avg</th><th>Absent</th><th>Room</th>'
            f'<th>Teacher</th></tr>{rows}</table><div class="small">Guardian: {pii(k.name(), "name")} · {pii(k.email(), "email")}</div></div>'), (1000, 600)


def insurance(k):
    n = k.name()
    return (f'{STYLE}<div class="pad"><h2>Member ID card</h2><div class="grid"><div>Member: {pii(n, "name")}</div><div>Member ID: {pii("XYZ" + str(k.r.randint(10**8, 10**9)), "id_number")}</div>'
            f'<div>Group: {k.r.randint(10**5, 10**6)}</div><div>Plan: PPO {k.r.choice(["Gold", "Silver"])} {k.r.randint(500, 5000)}</div><div>RxBIN {k.r.randint(10**5, 10**6)}</div>'
            f'<div>RxPCN {k.r.choice(["ADV", "WG"])}{k.r.randint(10, 99)}</div><div>Copay: PCP ${k.r.randint(10, 40)} / Spec ${k.r.randint(30, 80)} / ER ${k.r.randint(100, 500)}</div>'
            f'<div>Effective {k.r.randint(1, 12)}/01/2026</div></div><div class="muted small">Member services {pii("1-800-555-0133", "phone", "potentially_sensitive")}</div></div>'), (900, 480)


def dmv(k):
    n = k.name()
    return (f'{STYLE}<div class="pad"><h2>Vehicle registration</h2><div class="grid"><div>Owner: {pii(n, "name")}</div><div>DL #: {pii(k.r.choice("ABCDEFGHJKLMNP") + str(k.r.randint(10**6, 10**7)), "id_number")}</div>'
            f'<div>Address: {pii(k.street(), "address")}</div><div>{pii(k.city_line(), "address")}</div><div>Plate: {"".join(k.r.choice("ABCDEFGHJKLMNPRSTUVWXYZ0123456789") for _ in range(7))}</div>'
            f'<div>VIN: {"".join(k.r.choice("ABCDEFGHJKLMNPRSTUVWXYZ0123456789") for _ in range(17))}</div><div>Year {k.r.randint(2010, 2026)} · Class C</div>'
            f'<div>Fee ${k.r.randint(50, 400)}.00 · Expires {k.r.randint(1, 12)}/{k.r.randint(27, 30)}</div></div></div>'), (1000, 440)


def reviews(k):
    rows = "".join(f'<div style="margin-bottom:10px"><b>{pii(n, "name")}</b> <span class="muted small">★{k.r.randint(1, 5)} · Verified purchase · {k.r.randint(1, 12)}/{k.r.randint(1, 28)}/26</span>'
                   f'<div class="small">{k.f.paragraph(nb_sentences=2)}</div><div class="muted small">{k.r.randint(0, 300)} people found this helpful</div></div>'
                   for n in [k.name() for _ in range(5)])
    return f'{STYLE}<div class="pad"><h2>{k.f.catch_phrase()} · ★ 4.{k.r.randint(0, 9)} ({num(k, 100, 90000)})</h2>{rows}</div>', (1000, 780)


def forum(k):
    posts = "".join(f'<div class="msg"><div class="av">{k.initials(n)}</div><div><b>{n.split()[0].lower()}_{k.r.randint(1, 999)}</b> '
                    f'<span class="muted small">· {k.r.randint(1, 23)}h · {k.r.randint(1, 900)} pts</span><div class="small">{k.f.paragraph(nb_sentences=2)}</div></div></div>'
                    for n in [k.name() for _ in range(6)])
    return f'{STYLE}<div class="pad"><h2>r/{k.f.word()} · {k.f.sentence(nb_words=8)}</h2>{posts}</div>', (1000, 780)


def supportchat(k):
    n, agent = k.name(), k.f.first_name()
    lines = [(agent, f"Hi! I'm {pii(agent, 'name')} from support. How can I help?"),
             (n, f"my order {k.order()} never arrived"),
             (agent, "Sorry about that. Can you confirm the email on the account?"),
             (n, f"{pii(k.email(n), 'email')}"),
             (agent, "Thanks. And the last 4 of the card?"),
             (n, f"{k.r.randint(1000, 9999)}"),
             (agent, f"Got it. I've issued a refund of {k.price()}, ref RF-{k.r.randint(10**5, 10**6)}. Anything else?"),
             (n, f"can you also update my number to {pii(k.phone(), 'phone')}")]
    rows = "".join(f'<div class="small" style="margin:6px 0"><b>{pii(w, "name")}</b>: {t}</div>' for w, t in lines)
    return f'{STYLE}<div class="pad" style="max-width:600px"><h2>Chat with us</h2>{rows}</div>', (700, 620)


def appstore(k):
    return (f'{STYLE}<div class="pad"><h2>{k.f.word().title()}{k.r.choice(["ly", "ify", " Pro", "Hub"])}</h2><div class="muted">{k.f.company()} · '
            f'{k.r.choice(["Productivity", "Photo & Video", "Finance"])} · #{k.r.randint(1, 99)} in charts</div><div class="tiles">' +
            "".join(f'<div class="tile small"><div class="muted">{a}</div>{b}</div>' for a, b in [
                ("Ratings", f"{num(k, 100, 900000)}"), ("Age", f"{k.r.choice([4, 9, 12, 17])}+"), ("Size", f"{k.r.randint(20, 900)} MB"),
                ("Version", f"{k.r.randint(1, 9)}.{k.r.randint(0, 20)}.{k.r.randint(0, 9)}"), ("Languages", f"EN + {k.r.randint(1, 30)}")]) +
            f'</div><p class="small">{k.f.paragraph(nb_sentences=4)}</p><div class="small">Developer support: {pii("support@" + k.f.domain_name(), "email", "potentially_sensitive")}</div></div>'), (1000, 560)


def loanapp(k):
    n = k.name()
    rows = "".join(f'<div class="frow small"><div class="lab">{a}</div><div class="inp">{b}</div></div>' for a, b in [
        ("Full legal name", pii(n, "name")), ("Date of birth", pii(k.dob(), "date_of_birth")), ("SSN", pii(k.f.ssn(), "ssn")),
        ("Current address", pii(k.street() + ", " + k.city_line(), "address")), ("Employer", pii(k.f.company(), "organization", "potentially_sensitive")),
        ("Annual income", f"${num(k, 30000, 400000)}"), ("Loan amount", f"${num(k, 5000, 900000)}"), ("Term", f"{k.r.choice([15, 30])} years"),
        ("Phone", pii(k.phone(), "phone")), ("Email", pii(k.email(n), "email"))])
    return f'{STYLE}<div class="pad"><h2>Loan application · Step {k.r.randint(2, 4)} of 5</h2>{rows}</div>', (1000, 640)


def wideform(k, title, fields):
    rows = "".join(f'<div style="display:flex;padding:7px 0;border-bottom:1px solid var(--line)"><div style="width:{k.r.choice([280, 340, 400])}px" class="muted">{a}</div>'
                   f'<div>{b}</div></div>' for a, b in fields)
    return f'{STYLE}<div class="pad"><h2>{title}</h2>{rows}</div>', (1150, 640)


def taxreturn(k):
    n = k.name()
    return wideform(k, "Form 1040 · Review", [("Your first name and middle initial", pii(n.split()[0], "name")), ("Last name", pii(n.split()[-1], "name")),
        ("Your social security number", pii(k.f.ssn(), "ssn")), ("Home address", pii(k.street(), "address")), ("City, state, ZIP", pii(k.city_line(), "address")),
        ("Filing status", "Single"), ("Wages (line 1a)", f"{num(k, 30000, 300000)}"), ("Refund (line 35a)", f"{num(k, 100, 9000)}"),
        ("Routing number", pii(str(k.r.randint(10**8, 10**9 - 1)), "bank_account")), ("Account number", pii(str(k.r.randint(10**9, 10**12)), "bank_account"))])


def rental(k):
    n = k.name()
    return wideform(k, "Rental application", [("Applicant", pii(n, "name")), ("Date of birth", pii(k.dob(), "date_of_birth")),
        ("Current employer", pii(k.f.company(), "organization", "potentially_sensitive")), ("Monthly income", f"${num(k, 2000, 30000)}"),
        ("Previous landlord", pii(k.name(), "name")), ("Landlord phone", pii(k.phone(), "phone")), ("Pets", k.r.choice(["None", "1 cat", "1 dog"])),
        ("Move-in date", f"{k.r.randint(1, 12)}/1/27"), ("Driver's license", pii(k.r.choice("ABCDEFGHJKLMNP") + str(k.r.randint(10**6, 10**7)), "id_number"))])


def onboarding(k):
    n = k.name()
    return wideform(k, "New hire · Personal details", [("Legal name", pii(n, "name")), ("Preferred name", pii(n.split()[0], "name")),
        ("Personal email", pii(k.email(n), "email")), ("Mobile", pii(k.phone(), "phone")), ("Emergency contact", pii(k.name(), "name")),
        ("Start date", f"{k.r.randint(1, 12)}/{k.r.randint(1, 28)}/27"), ("Department", k.r.choice(["Engineering", "Sales", "Ops"])),
        ("Manager", pii(k.name(), "name")), ("Laptop", k.r.choice(["MacBook Pro 14", "ThinkPad X1"])), ("Badge #", str(k.r.randint(10**4, 10**5)))])


def passport(k):
    n = k.name()
    return wideform(k, "Passport renewal · Confirm", [("Surname", pii(n.split()[-1].upper(), "name")), ("Given names", pii(n.split()[0].upper(), "name")),
        ("Passport number", pii(str(k.r.randint(10**8, 10**9 - 1)), "id_number")), ("Date of birth", pii(k.dob(), "date_of_birth")),
        ("Place of birth", f"{k.f.city()}, {k.f.state_abbr()}"), ("Sex", k.r.choice(["F", "M", "X"])), ("Mailing address", pii(k.street() + ", " + k.city_line(), "address")),
        ("Fee", "$130.00"), ("Processing", k.r.choice(["Routine", "Expedited"]))])


def shiplabel(k):
    a, b = k.name(), k.name()
    return (f'{STYLE}<div class="pad mono" style="max-width:520px;white-space:normal;border:2px solid var(--fg)"><b>PRIORITY MAIL 2-DAY</b><hr>'
            f'<div class="small">FROM:<br>{pii(a.upper(), "name")}<br>{pii(k.street().upper(), "address")}<br>{pii(k.city_line().upper(), "address")}</div><hr>'
            f'<div>SHIP TO:<br><b>{pii(b.upper(), "name")}</b><br>{pii(k.street().upper(), "address")}<br>{pii(k.city_line().upper(), "address")}</div><hr>'
            f'<div class="small">USPS TRACKING # 9405 {k.r.randint(1000, 9999)} {k.r.randint(1000, 9999)} {k.r.randint(1000, 9999)} {k.r.randint(10, 99)}<br>'
            f'WT {k.r.randint(1, 30)} LB {k.r.randint(0, 15)} OZ · ZONE {k.r.randint(1, 9)} · C{k.r.randint(100, 999)}</div></div>'), (600, 620)


ROUND = {"bank": bank, "feed": feed, "admin": admin, "flight": flight, "stocks": stocks,
         "medical": medical, "payroll": payroll, "kanban": kanban, "crypto": crypto, "crm": crm,
         "gradebook": gradebook, "hotel": hotel, "logs": logs, "shipping": shipping, "invoices": invoices,
         "filemanager": filemanager, "router": router, "rides": rides, "jobs": jobs, "music": music,
         "history": history, "cloud": cloud, "w2": w2, "pharmacy": pharmacy, "pwmanager": pwmanager,
         "linkchat": linkchat, "apidocs": apidocs, "prreview": prreview, "backupcodes": backupcodes, "sessions": sessions,
         "search": search, "bookmarks": bookmarks, "shortener": shortener, "newsletter": newsletter, "linkbio": linkbio,
         "contacts": contacts, "sms": sms, "videocall": videocall, "weather": weather, "directions": directions,
         "thread": thread, "delivery": delivery, "realestate": realestate, "tickets": tickets, "timesheet": timesheet,
         "compare": compare, "nutrition": nutrition, "carlisting": carlisting, "seatmap": seatmap, "settingsdense": settingsdense,
         "roster": roster, "directory": directory, "conference": conference, "leaderboard": leaderboard, "members": members,
         "bankstatement": bankstatement, "emr": emr, "school": school, "insurance": insurance, "dmv": dmv,
         "reviews": reviews, "forum": forum, "supportchat": supportchat, "appstore": appstore, "loanapp": loanapp,
         "taxreturn": taxreturn, "rental": rental, "onboarding": onboarding, "passport": passport, "shiplabel": shiplabel}


def build(templates, seeds, out_dir, variants):
    out_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    for i, seed in enumerate(seeds):
        tname = list(templates)[i % len(templates)]
        k = Fake(seed)
        body, size = templates[tname](k)
        font, fsize = k.r.choice(FONTS[:3]), k.r.choice([12, 13, 14])
        for theme, dpr in variants:
            name = f"{tname}_s{seed}_{theme}{dpr}x"
            ann = render(name, body, size, theme, dpr, font, fsize, out_dir)
            ann.update(type=tname, group=f"{tname}_s{seed}")
            (out_dir / f"{name}.json").write_text(json.dumps(ann, indent=1))
            n += 1
    return n


if __name__ == "__main__":
    if sys.argv[1] == "sealed":
        print(build(SEALED, range(5000, 5050), DATA / "sealed", [("light", 2), ("dark", 1)]))
    else:
        rnd, names = sys.argv[2], sys.argv[3].split(",")
        print(build({t: ROUND[t] for t in names}, range(7000 + 100 * int(rnd), 7000 + 100 * int(rnd) + 10),
                    DATA / "rounds" / rnd, [("light", 2), ("dark", 1)]))
