"""python evaluate.py practice, or python evaluate.py final. reads every photo and marks the answers."""
import json
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

from checker.compare import compare
from checker.photo import words
from checker.read import read_note
from make_notes import TODAY

which = sys.argv[1] if len(sys.argv) > 1 else "practice"
folder = Path(__file__).parent / "notes" / which
orders, key = json.loads((folder / "orders.json").read_text()), json.loads((folder / "answer_key.json").read_text())

caught, planted, hedged, extra, extra_notes, untouched, passed, slipped = Counter(), Counter(), Counter(), [], set(), 0, 0, []
for photo in sorted(folder.glob("*.jpg")):
    number = photo.stem.split("_")[0]
    text = words(Image.open(photo))
    result = compare(read_note(text, orders), orders, TODAY)
    said = list(result["problems"])
    mine = [k for k in key if k["note"] == number]
    for k in mine:
        planted[k["kind"]] += 1
        # a wrong strength shows up as one thing not ordered and one thing missing, and either is enough to stop it
        wanted = {"wrong strength": {"missing"}, "wrong batch": {"wrong batch", "check the batch"}}.get(k["kind"], {k["kind"]})
        hit = [p for p in said if p["kind"] in wanted and p["item"] == k["item"]]
        unsure = [p for p in said if p["kind"] == "cannot read" and p["item"] == k["item"]]
        caught[k["kind"]] += bool(hit)
        hedged[k["kind"]] += bool(unsure and not hit)
        if not hit and not unsure:
            # the worst kind. was the note stopped for some other reason, or did it go straight through?
            slipped.append((photo.name, k["kind"], k["item"], "the note was stopped anyway" if result["problems"] else "NOTHING was raised on this note"))
        for p in hit + unsure:
            said.remove(p)
        if k["kind"] == "wrong strength":
            said = [p for p in said if not (p["kind"] == "not ordered" and p["item"].split()[0] == k["item"].split()[0])]
    if said:
        extra_notes.add(photo.name)
        extra += [(photo.name, p) for p in said]
    if not mine:
        untouched += 1
        passed += not result["problems"]

print(f"{'mistake':18}{'caught':>10}{'asked a person':>17}")
for kind in planted:
    print(f"{kind:18}{caught[kind]:>5} of {planted[kind]:<3}{hedged[kind]:>12}")
print(f"{'all':18}{sum(caught.values()):>5} of {sum(planted.values()):<3}{sum(hedged.values()):>12}")
for miss in slipped:
    print("   missed:", ", ".join(miss))
print(f"\n{passed} of {untouched} notes with nothing wrong went straight through")
print(f"{len(extra)} questions about things that were fine, on {len(extra_notes)} notes")
for name, p in extra if "-v" in sys.argv else []:
    print(f"   {name}: {p['kind']}, {p['item']}. {p['detail']}")
