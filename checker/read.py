"""turns the words on a delivery note into lines i can check.

the words come from a photo, so they come out a bit wrong. a 0 looks like an O, a 5 looks like an S.
i only fix a letter when the place it sits in can only hold a number, or when it matches something on the order.
"""
import re
from datetime import date
from difflib import SequenceMatcher

LOOKS_LIKE = str.maketrans({"O": "0", "o": "0", "D": "0", "Q": "0", "I": "1", "l": "1", "|": "1", "i": "1", "Z": "2", "z": "2", "S": "5", "s": "5", "B": "8", "G": "6"})
MONTHS = {m: n for n, m in enumerate(["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], start=1)}


def number(text):
    """a whole number, or nothing if it cannot be one."""
    fixed = re.sub(r"[^\d]", "", (text or "").translate(LOOKS_LIKE))
    return int(fixed) if fixed else None


def expiry(text):
    """03/2028 or MAR 2028. a pack is good until the last day of that month."""
    text = (text or "").strip().upper()
    # a faint 0 comes out as a 6. there is no month 62 and no year 2628, so those can only be 02 and 2028
    text = re.sub(r"^6(?=[1-9]\D)", "0", text)
    text = re.sub(r"26(?=\d\d$)", "20", text) if re.search(r"26\d\d$", text) else text
    named = re.match(r"([A-Z0-9]{3})[\s./-]*([0-9OSIBZ]{4})$", text)
    if named:
        close = max(MONTHS, key=lambda m: SequenceMatcher(None, m, named[1]).ratio())
        year = number(named[2])
        if SequenceMatcher(None, close, named[1]).ratio() > 0.6 and 2020 <= year <= 2045:
            return date(year, MONTHS[close], 1)
    plain = re.match(r"([0-9OSIBZL|]{1,2})\s*[/.\-1]\s*([0-9OSIBZ]{4})$", text)
    if plain:
        month, year = number(plain[1]), number(plain[2])
        if month and 1 <= month <= 12 and 2020 <= year <= 2045:
            return date(year, month, 1)
    return None


def settle(read, expected):
    """a batch number is letters in some places and numbers in others, and the supplier's own list says which.

    so an O sitting where a number belongs is a 0. i never change anything that could be a real difference, like a 3 and an 8.
    """
    if len(read) != len(expected):
        return read
    back = {"0": "O", "1": "I", "2": "Z", "5": "S", "8": "B", "6": "G"}
    return "".join(r.translate(LOOKS_LIKE) if e.isdigit() else back.get(r, r) for r, e in zip(read, expected))


def alike(a, b):
    tidy = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
    return SequenceMatcher(None, tidy(a), tidy(b)).ratio()


def read_note(text, orders):
    """returns the order it belongs to and one row for each line of medicine.

    every row is  name | batch | expiry | boxes. anything i cannot read stays empty, and an empty box is a question for a person.
    """
    order_number = None
    for found in re.findall(r"P[O0D]{1,2}[\s\-—–:.]*([0-9OSIBZl|]{4})", text):
        guess = f"PO-{number(found):04d}"
        order_number = guess if guess in orders else order_number or guess
    order = orders.get(order_number)

    rows, unread = [], []
    for line in text.splitlines():
        line = re.sub(r"[_~*“”\"]", " ", line).strip(" |[]")
        ends = re.search(r"([A-Za-z0-9|]{1,3}[\s/.\-]{0,2}[0-9OSIBZ]{4})[\s|\]\[]+([0-9OSIBZlio|]{1,4})(?:[\s|.,:;\]_\-]+.{0,3})?$", line)
        if not ends:
            if order and any(alike(line[: len(i["name"])], i["name"]) > 0.75 for i in order["items"]):
                unread.append(line)  # it looks like a medicine and i could not get the numbers out of it
            continue
        front = re.sub(r"\s*\|\s*", " ", line[: ends.start()]).strip()
        words = front.split()
        if len(words) < 2:
            continue
        # lg on a medicine is 1g, and Smg is 5mg. there is no other way to read those
        words = [re.sub(r"^S[mn]g$", "5mg", re.sub(r"^[lI](?=m?c?g$)", "1", w)) for w in words]
        name, batch = " ".join(words[:-1]), re.sub(r"[^A-Za-z0-9]", "", words[-1]).upper()
        rows.append({"name": name, "batch": batch, "expiry": expiry(ends[1]), "expiry_text": ends[1].strip(), "boxes": number(ends[2]), "line": line})
    return {"order": order_number, "rows": rows, "unread": unread}
