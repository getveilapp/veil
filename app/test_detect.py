"""Run: python test_detect.py   False-positive and recall checks on real UI text."""
import sys
from pathlib import Path

import entropy
import merge
import ocr
import pii_model
import regex_detector


def found(module, *lines, conf=0.95):
    items = [{"id": i, "text": t, "box": [0, 40 * i, 10 * len(t), 40 * i + 20], "confidence": conf}
             for i, t in enumerate(lines)]
    return [lines[d["ocr_id"]][d["start"]:d["end"]] for d in module.detect(items)]


# store page text that used to be blacked out
page = ["Search everything at Walmart online and in store", "My Items", "Reorder", "Account", "Pickup",
        "Aroma Tray, 26dB Quiet Humidifier for Home,", "Baby Bedroom, White", "Custom Humidity Setting, Light Indicator &",
        "Precise Humidity Control.", "Any Austin - YouTube", "Account - $0.00"]
assert not found(pii_model, *page), found(pii_model, *page)
assert not found(entropy, *page), found(entropy, *page)
chess = ["5 2. Bc4 d6 3. Qh5 Nd7 4. b4 b6 5. Qxf7#", "EffectiveMin (314) +9", "9:44", "shazistiredd (171) -229", "9:19"]
assert not found(pii_model, *chess), found(pii_model, *chess)  # move numbers and ratings are not phones
wallet = ["Sent 64.8957 USDC 0x9b1e80...296f 12 Dec $17", "Received 40.73 ETH Oxfdfd81…c025 3 Dec $233"]
assert not [f for f in found(pii_model, *wallet) if "$" in f or "fd" in f or "296f" in f], found(pii_model, *wallet)
links = ["check this https://youtu.be/cpPc0Rh9tQa", "Portfolio · youtube.com/@rCkZrGXjD", "sho.rt/W9m4kF3 12,044 clicks",
         "https://news.example.com/r/xtJ5iZ2pGi?u=H5XavmNujUG8"]
assert not found(pii_model, *links) and not found(entropy, *links), (found(pii_model, *links), found(entropy, *links))
assert entropy.plain_link("youtu.be/x") and not entropy.plain_link("https://a.com/reset?token=Kx9vT2mLqR8wZ4nB")
assert found(regex_detector, "Gate code 5247 • leave at door") == ["5247"]  # no colon between name and code
chat = ["Chat with us", "Aaron: Hi! I'm Aaron from support.", "Katelyn Farmer: my order never arrived",
        "Aaron: Can you confirm the email?", "Katelyn Farmer: 8013", "Note: replies within 1 day", "Note: or call us"]
assert found(regex_detector, *chat) == ["Aaron", "Katelyn Farmer", "Aaron", "Katelyn Farmer"], found(regex_detector, *chat)
codes = ["Two-factor backup codes", "6310-7361", "2586-6071 2489-8756", "Version 2.4"]
assert found(regex_detector, *codes) == ["6310-7361", "2586-6071", "2489-8756"], found(regex_detector, *codes)
assert not found(regex_detector, "Order history", "6310-7361")  # no backup-codes heading: just a number
ec2 = ["i-fd100b3aa0d880c77 t3.micro running us-east-1a 10.4.2.9 41%", "i-486ac5f8477444483 c6g.xlarge stopped us-east-2b"]
assert not [f for f in found(pii_model, *ec2) if "i-" in f or "micro" in f or "xlarge" in f], found(pii_model, *ec2)
trips = ["Dec 4 · 3:12 PM 4417 Rachel Ville Apt. 912 → Union Station 12.3 mi · 25 min $43.10",
         "Q3_report_2026.pdf 12/3/26 4:10 PM 494 MB Folder"]
assert [f for f in found(pii_model, *trips) if "Rachel" in f] and not [f for f in found(pii_model, *trips)
        if "MB" in f], found(pii_model, *trips)  # "Union Station" is flagged again: see the kanban case below
assert all(pii_model.ADDRESS_SHAPE.search(a) for a in ["88 Oak Street", "Denver, CO 80203", "Hauptstraße 12", "SW1A 1AA"])
caps = ["STATEMENT Period 3/01/26 - 3/28/26", "THOMAS TAYLOR", "4417 RACHEL VILLE APT. 912", "WARNERBURGH, MN 59837"]
got = found(pii_model, *caps)
assert "THOMAS TAYLOR" in got and any("WARNERBURGH" in g for g in got), got
kanban = ["ENG-4978 • P2 • 5 pts", "Optimize B2B channels", "due 2/18 Sharon Washington", "ENG-4851 • P1 • 3 pts"]
assert [f for f in found(pii_model, *kanban) if "Sharon Washington" in f], found(pii_model, *kanban)
board = ["Rank Rep Region Revenue Deals Quota Move", "1 Todd Wilson Central $412,880 41 121%", "2 Amanda Craig West $90,112 12 88%"]
assert not [f for f in found(pii_model, *board) if f in ("Central", "West")], found(pii_model, *board)
specs = ["Mileage 48,210 mi", "Drive AWD", "MPG 28 city / 34 hwy", "Gate D", "Beds 3", "Baths 2.5"]
assert not [f for f in found(pii_model, *specs) if f.strip() in ("Drive", "MPG", "Gate D", "Beds", "Baths")], found(pii_model, *specs)
grades = ["ID Student HW1 HW2 Quiz Mid Lab Grade", "4823911 Judy Miller 55 86 71 92 66 B+ 94%"]
assert not [f for f in found(pii_model, *grades) if f.strip().isdigit()], found(pii_model, *grades)
assert not pii_model.SHAPE["password"]("********") and pii_model.SHAPE["password"]("cs&JHB#47v&Gy")
assert pii_model.SHAPE["ssn"]("512-44-9081")
assert pii_model.SHAPE["iban"]("GB82 WEST 1234 5698 7654 32") and pii_model.SHAPE["email"]("a.b@example.com")
bank = ["Date Description Reference Amount", "POS SMITH LLC 4411 REF 6519240377 -$54.10", "123343", "905619", "2/28"]
assert not [f for f in found(pii_model, *bank) if f.strip().replace("/", "").isdigit()], found(pii_model, *bank)
assert not found(entropy, "grid-template-Columns-layout")
assert not found(pii_model, "Name: Maria Gonzalez", conf=0.2)  # OCR junk
assert not found(pii_model, "Dear Customer,"), found(pii_model, "Dear Customer,")

# things that must still be caught
assert found(pii_model, "Hi, Alex K") == ["Alex K"]
assert found(pii_model, "Name: Daniel Kim") == ["Daniel Kim"]
assert found(pii_model, "Maria Gonzalez 10:42 AM", "hey can you send me the login?") == ["Maria Gonzalez"]
assert found(pii_model, "Ships to Springfield, 62701") == ["Springfield, 62701"]
assert found(pii_model, "Plano, TX 75074") and not found(pii_model, "Order 88120-B is being prepared")
assert found(pii_model, "3000 Northside Blvd") == ["3000 Northside Blvd"]
assert found(entropy, "key is zX81kQp02LmN7vRt93Bd")
assert found(entropy, "secret wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY")
assert found(entropy, "dGhpc2lz/YS9mYWtl/c2VjcmV0/a2V5MTIz/eA==")
for line in ["getUserById2 handleClick404Error", "File names: Screenshot2026-12-21at10.42, IMG_20261221_143055",
             "Edited2hoursagobySam", "useEffect2Cleanup.tsx", "Q4_Report_Final_v2_2026.pdf",
             "src/components/Button2/index"]:
    assert not found(entropy, line), line

def kinds(line):
    return [(k, line[s:e]) for s, e, k, _, _ in regex_detector.find_spans(line)]


# keys are named by what they are, also when two sit on one line
assert kinds("GITHUB_TOKEN=abc123def456")[0][0] == "github_token"
assert kinds("STRIPE_KEY=abc123def456")[0][0] == "api_key"
assert kinds("DB_PASSWORD=abc123def456")[0][0] == "password"
assert {k for k, _ in kinds("token: abc123def pass: zzz999yyy")} >= {"access_token", "password"}
assert kinds("ssh deploy@203.@.113.42")[0][0] == "ip_address"  # OCR read 0 as @
assert kinds("deploy@1o.0.4.17's password")[0][0] == "ip_address"  # ... or as o
assert ("email", "maria.gonzalez@example. com") in kinds("SUPPORT_EMAIL=maria.gonzalez@example. com")  # OCR space
assert not any(k == "email" for k, _ in kinds("ping me@site. Thanks"))
assert not kinds("build 1.2.3.4") and not kinds("v1.O.2.3")
for line, value in [("Bank account: 000123456789", "000123456789"), ("Routing: 110000000", "110000000"),
                    ("Driver license: D1234567", "D1234567"), ("pin: 8842", "8842"), ("the door code is 4471", "4471"),
                    ("IP 2001:db8::8a2e:370:7334", "2001:db8::8a2e:370:7334"), ("my social is 219 09 9999", "219 09 9999"),
                    ("pw hunter2", "hunter2"), ("use password Maple!Leaf88 for it", "Maple!Leaf88"), ("CVV: 737", "737")]:
    assert value in [v for _, v in kinds(line)], (line, kinds(line))
for line in ["South Joshua, PW 51545", "build 1.2.3.4 is live", "password is required", "the token is expired", "Meeting at 14:32:07",
             "zip code: 62704", "Order #: 100482", "std::vector", "Password: ********"]:
    assert not kinds(line), (line, kinds(line))
assert not found(entropy, "UUID: 123e4567-e89b-12d3-a456-426614174000")

# a half-matched secret is hidden whole, and a trailing "!" stays part of a password
t = "From: <jordan.ramirez@example.com>"
assert t[slice(*merge._whole_token(t, 14, 25))] == "jordan.ramirez@example.com"
t = "login: bob / Summer2026!"
assert t[slice(*merge._whole_token(t, 13, 24))] == "Summer2026!"
t = "password:abc123."
assert t[slice(*merge._whole_token(t, 9, 12))] == "abc123"
t = "reset: https://example.com/reset?token=Kx9vT2mLqR8wZ4nB now"
assert t[slice(*merge._whole_token(t, 39, 55))] == "https://example.com/reset?token=Kx9vT2mLqR8wZ4nB"

# plain words and numbers are never joined
assert not any(ocr.TECH.search(w) for w in ("January", "2025", "Branches", "Hello"))
assert found(pii_model, "Alex Kumar 9:15 AM") == ["Alex Kumar"]
assert not found(pii_model, "Last Updated 3:30 PM")

# small text on a 1x dark screen: Vision skipped whole rows until images under 1600 px wide were upscaled
# A value followed by narrow punctuation ("0142." "4242,"): the box must still cover the whole last glyph.
import numpy as np
from PIL import Image, ImageDraw, ImageFont
font = ImageFont.load_default(size=40)
for line, value in (("call (415) 555-0142.", "555-0142"), ("card 4242 4242 4242 4242, exp 08/29", "4242 4242 4242 4242")):
    img = Image.new("RGB", (1000, 80), "white")
    ImageDraw.Draw(img).text((10, 15), line, fill="black", font=font)
    arr = np.array(img)
    ink_x = np.where((arr < 128).any(axis=(0, 2)))[0]
    item = {"text": line, "box": [int(ink_x[0]), 15, int(ink_x[-1]) + 1, 65]}
    s0 = line.index(value)
    want = 10 + ImageDraw.Draw(img).textbbox((0, 0), line[:s0 + len(value)], font=font)[2]  # right edge of the last glyph
    box = merge.refined_span_box(arr, item, s0, s0 + len(value))
    assert box[2] >= want, (line, box, want)

if sys.platform == "darwin":
    import cv2
    rows = [i["text"] for i in ocr._vision(cv2.imread(str(Path(__file__).parent / "data/small_dark_contacts.png")))]
    assert "Luke Woods" in rows and "+1 800 555 0145" in rows, rows
print("ok")
