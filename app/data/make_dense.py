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

from make_web import FONTS, Fake, pii, render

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
ROUND = {}  # filled in round by round; never the sealed types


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
