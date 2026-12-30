"""compares what the note says with what was ordered. it lists the problems and a person decides."""
import re
from datetime import date

from checker.read import alike, settle

SHORTEST_LIFE = 180  # days. a store does not want stock that runs out in a few months
SAME_NAME = 0.86


def months_ahead(day, today):
    return (day.year - today.year) * 12 + day.month - today.month


def nearly(a, b):
    """how many letters have to change, go or be added to turn one into the other. up to two looks like a bad photo."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, start=1):
        last, row[0] = row[0], i
        for j, y in enumerate(b, start=1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (x != y))
    return row[-1] <= 2


def compare(note, orders, today=None):
    today = today or date.today()
    problems = []

    def problem(kind, item, detail):
        problems.append({"kind": kind, "item": item, "detail": detail})

    order = orders.get(note["order"])
    if order is None:
        problem("unknown order", note["order"] or "no number", "I cannot match this note to an order, so nothing on it has been checked.")
        return {"problems": problems, "ready": []}

    waiting, ready = {i["name"]: i for i in order["items"]}, []
    for row in note["rows"]:
        name = max(waiting, key=lambda n: alike(n, row["name"]), default=None)
        if name is None or alike(name, row["name"]) < SAME_NAME or not same_strength(name, row["name"]):
            problem("not ordered", row["name"], f"This is on the note and not on order {note['order']}. Check the name and the strength.")
            continue
        item = waiting.pop(name)
        before = len(problems)
        # the supplier sends the batch numbers ahead of the van. the note and the boxes should say the same
        batch = settle(row["batch"], item["batch"])
        if batch != item["batch"]:
            if nearly(batch, item["batch"]):
                problem("check the batch", name, f"I read {batch} and the supplier said {item['batch']}. That might only be the photo, so look at the box.")
            else:
                problem("wrong batch", name, f"The note says {batch or 'nothing I can read'} and the supplier said {item['batch']}.")
        if row["expiry"] is None:
            problem("cannot read", name, f"I cannot read the expiry date. It looks like '{row['expiry_text']}'.")
        elif months_ahead(row["expiry"], today) * 30 < SHORTEST_LIFE:
            problem("short expiry", name, f"It runs out in {row['expiry']:%B %Y}.")
        if row["boxes"] is None:
            problem("cannot read", name, "I cannot read how many boxes came.")
        elif row["boxes"] != item["boxes"]:
            problem("wrong quantity", name, f"{item['boxes']} ordered and {row['boxes']} on the note.")
        if len(problems) == before:
            ready.append({"name": name, "batch": batch, "expiry": row["expiry"].isoformat(), "boxes": row["boxes"]})
    for line in note["unread"]:
        close = max(waiting, key=lambda n: alike(n, line[: len(n)]), default=None)
        if close and alike(close, line[: len(close)]) > 0.75:
            waiting.pop(close)
            problem("cannot read", close, f"This line is on the note and I could not read it. It looks like '{line}'.")
    for name, item in waiting.items():
        problem("missing", name, f"{item['boxes']} ordered and it is not on the note.")
    return {"problems": problems, "ready": ready}


def same_strength(a, b):
    """amoxicillin 250mg and amoxicillin 500mg are nearly the same words and they are not the same medicine."""
    digits = lambda t: re.findall(r"\d+(?:\.\d+)?", t)
    return digits(a) == digits(b)
