"""makes up orders and draws the delivery notes that came with them, looking like photos somebody took on a loading bay.

python make_notes.py practice    20 notes i was allowed to look at while i built it
python make_notes.py final       50 notes for the real test, with different orders and different mistakes
python make_notes.py second      50 more, for after i fixed what the first 50 showed me
"""
import json
import random
import sys
from datetime import date
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).parent
TODAY = date(2027, 1, 4)
FONTS = "/usr/share/fonts/truetype/"
MEDICINES = ["Amoxicillin 250mg capsules", "Amoxicillin 500mg capsules", "Metformin 500mg tablets", "Metformin 850mg tablets", "Amlodipine 5mg tablets",
             "Amlodipine 10mg tablets", "Atorvastatin 20mg tablets", "Atorvastatin 40mg tablets", "Omeprazole 20mg capsules", "Paracetamol 500mg tablets",
             "Ibuprofen 400mg tablets", "Salbutamol 100mcg inhaler", "Furosemide 40mg tablets", "Ramipril 2.5mg capsules", "Ramipril 5mg capsules",
             "Levothyroxine 25mcg tablets", "Levothyroxine 100mcg tablets", "Prednisolone 5mg tablets", "Warfarin 1mg tablets", "Warfarin 5mg tablets",
             "Sertraline 50mg tablets", "Lansoprazole 30mg capsules", "Doxycycline 100mg capsules", "Ceftriaxone 1g injection"]
OTHER_STRENGTH = {a: b for a in MEDICINES for b in MEDICINES if a != b and a.split()[0] == b.split()[0]}


def make_batch(rng):
    return "".join(rng.choice("ABCDEFGHJKLMNPRTUVWXYZ") for _ in range(2)) + "".join(rng.choice("0123456789") for _ in range(4)) + rng.choice("ABCDEFGHJKLMNPRTUVWXYZ")


def month_from(today, ahead):
    total = today.year * 12 + today.month - 1 + ahead
    return date(total // 12, total % 12 + 1, 1)


def make_order(number, rng):
    names = rng.sample(MEDICINES, rng.randint(4, 6))
    return f"PO-{number}", {"items": [{"name": n, "batch": make_batch(rng), "boxes": rng.choice([5, 10, 12, 20, 24, 36, 40, 48, 60, 100])} for n in names]}


def make_note(number, order, how_many, rng):
    """what the note says. how_many is how many mistakes to put on it."""
    rows = [{**i, "expiry": month_from(TODAY, rng.randint(12, 34))} for i in order["items"]]
    key, touched = [], set()
    kinds = ["wrong batch", "short expiry", "missing", "wrong quantity", "wrong strength", "not ordered"]
    for kind in rng.sample(kinds, how_many):
        free = [r for r in rows if r["name"] not in touched and (kind != "wrong strength" or (r["name"] in OTHER_STRENGTH and OTHER_STRENGTH[r["name"]] not in {x["name"] for x in rows}))]
        if not free:
            continue
        row = rng.choice(free)
        touched.add(row["name"])
        name = row["name"]
        if kind == "wrong batch":
            row["batch"] = make_batch(rng)
        elif kind == "short expiry":
            row["expiry"] = month_from(TODAY, rng.randint(1, 4))
        elif kind == "missing":
            rows.remove(row)
        elif kind == "wrong quantity":
            row["boxes"] = rng.choice([q for q in (5, 10, 12, 20, 24, 36, 40, 48) if q != row["boxes"]])
        elif kind == "wrong strength":
            row["name"] = OTHER_STRENGTH[name]
            touched.add(row["name"])
        else:
            name = rng.choice([m for m in MEDICINES if m not in {x["name"] for x in rows} | {i["name"] for i in order["items"]} | touched])
            touched.add(name)
            rows.append({"name": name, "batch": make_batch(rng), "boxes": 10, "expiry": month_from(TODAY, 20)})
        key.append({"note": number, "kind": kind, "item": name})
    return rows, key


def draw(number, rows, supplier, rough, rng):
    """three suppliers with three different layouts, then the kind of photo you get in real life."""
    plain, bold = [("liberation/LiberationSans-Regular.ttf", "liberation/LiberationSans-Bold.ttf"), ("dejavu/DejaVuSerif.ttf", "dejavu/DejaVuSerif-Bold.ttf"),
                   ("dejavu/DejaVuSansMono.ttf", "dejavu/DejaVuSansMono-Bold.ttf")][supplier]
    f = lambda size, face=plain: ImageFont.truetype(FONTS + face, size)
    page = Image.new("L", (1240, 1000), 252)
    d = ImageDraw.Draw(page)
    d.text((80, 60), ["Harbourside Pharma", "NORTHFOLD WHOLESALE", "Kestrel Medical Supply"][supplier], font=f(40, bold), fill=20)
    d.text((80, 125), f"DELIVERY NOTE      Order {number}      {TODAY:%d/%m/%Y}", font=f(26), fill=20)
    columns = [(80, "Product"), (640, "Batch"), (830, "Expiry"), (1030, "Boxes")]
    for x, title in columns:
        d.text((x, 215), title, font=f(26, bold), fill=20)
    for n, r in enumerate(rows):
        y = 275 + n * 58
        when = f"{r['expiry']:%m/%Y}" if supplier != 1 else f"{r['expiry']:%b %Y}".upper()
        for (x, _), text in zip(columns, [r["name"], r["batch"], when, str(r["boxes"])]):
            d.text((x, y), text, font=f(26), fill=30)
        if supplier == 0:
            d.line((70, y + 44, 1170, y + 44), fill=170, width=1)
    d.text((80, 850), "Received by ______________________   Date ______________", font=f(24), fill=40)

    noise = np.random.default_rng(rng.randint(0, 10**9))
    page = page.rotate(rng.uniform(-1.2, 1.2) * (2 if rough else 1), fillcolor=235, resample=Image.BICUBIC, expand=False)
    a = np.asarray(page, dtype=float)
    shade = np.linspace(1, rng.uniform(0.72, 0.95), a.shape[1])[None, :]  # one side of the page is in shadow
    a = a * shade + noise.normal(0, 14 if rough else 6, a.shape)
    page = Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    if rough:  # out of focus and too far away
        page = page.resize((620, 500), Image.BILINEAR).resize((1240, 1000), Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.8))
    return page


def main(which):
    seed, first, count = {"practice": (1, 1001, 20), "final": (2027, 5001, 50), "second": (2028, 7001, 50)}[which]
    rng = random.Random(seed)
    folder = HERE / "notes" / which
    folder.mkdir(parents=True, exist_ok=True)
    orders, key = {}, []
    for n in range(count):
        number, order = make_order(first + n, rng)
        orders[number] = order
        rough = n % 6 == 5
        rows, mistakes = make_note(number, order, rng.choice([0, 0, 1, 1, 2]), rng)
        key += mistakes
        draw(number, rows, n % 3, rough, rng).save(folder / f"{number}{'_rough' if rough else ''}.jpg", quality=70)
    (folder / "orders.json").write_text(json.dumps(orders, indent=1))
    (folder / "answer_key.json").write_text(json.dumps(key, indent=1))
    print(f"{count} notes, {len(key)} mistakes on {len({k['note'] for k in key})} of them")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "practice")
