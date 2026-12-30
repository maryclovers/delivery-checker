import sys
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent))
import checker.web as web
from checker.compare import compare
from checker.read import expiry, number, read_note, settle

ROOT = Path(__file__).parent.parent
TODAY = date(2027, 1, 4)
ORDERS = {"PO-1234": {"items": [{"name": "Amoxicillin 500mg capsules", "batch": "AB1230C", "boxes": 20}, {"name": "Warfarin 1mg tablets", "batch": "KL5555M", "boxes": 5}]}}
GOOD = "DELIVERY NOTE Order PO-1234\nAmoxicillin 500mg capsules   AB1230C   03/2029   20\nWarfarin 1mg tablets   KL5555M   MAY 2028   5\nReceived by ____"


def kinds(text):
    return [(p["kind"], p["item"].split()[0]) for p in compare(read_note(text, ORDERS), ORDERS, TODAY)["problems"]]


def test_a_good_note_goes_through():
    result = compare(read_note(GOOD, ORDERS), ORDERS, TODAY)
    assert result["problems"] == [] and [r["boxes"] for r in result["ready"]] == [20, 5]


@pytest.mark.parametrize("old, new, expected", [
    ("AB1230C", "ZZ9999Z", [("wrong batch", "Amoxicillin")]),
    ("AB1230C", "AB1280C", [("check the batch", "Amoxicillin")]),           # a 3 and an 8 could be a real difference
    ("03/2029", "03/2027", [("short expiry", "Amoxicillin")]),
    ("   20\n", "   10\n", [("wrong quantity", "Amoxicillin")]),
    ("500mg", "250mg", [("not ordered", "Amoxicillin"), ("missing", "Amoxicillin")]),
    ("Warfarin 1mg tablets   KL5555M   MAY 2028   5\n", "", [("missing", "Warfarin")]),
    ("PO-1234", "PO-9999", [("unknown order", "PO-9999")]),
    ("PO-1234", "", [("unknown order", "no")]),
    ("03/2029", "3?/2O&9", [("cannot read", "Amoxicillin")]),
])
def test_each_problem_is_named(old, new, expected):
    assert kinds(GOOD.replace(old, new)) == expected


@pytest.mark.parametrize("old, new", [("AB1230C", "ABI23OC"), ("Warfarin 1mg", "Warfarin lmg"), ("PO-1234", "P0-I234"), ("03/2029", "63/2629"), ("KL5555M", "KLSSS5M")])
def test_a_camera_slip_with_only_one_meaning_is_forgiven(old, new):
    assert kinds(GOOD.replace(old, new)) == []


def test_ten_times_the_strength_is_never_the_same_medicine():
    orders = {"PO-1234": {"items": [{"name": "Warfarin 1mg tablets", "batch": "KL5555M", "boxes": 5}]}}
    result = compare(read_note("Order PO-1234\nWarfarin 10mg tablets KL5555M 05/2029 5", orders), orders, TODAY)
    assert result["ready"] == [] and result["problems"][0]["kind"] == "not ordered"


def test_helpers():
    assert number("l2") == 12 and number("--") is None
    assert expiry("SEP 2028") == date(2028, 9, 1) and expiry("5EP 2028") == date(2028, 9, 1) and expiry("13/2028") is None
    assert settle("AB12OOC", "AB1200C") == "AB1200C" and settle("AB18", "AB13") == "AB18"


@pytest.fixture
def visitor():
    web.recent.clear()
    return TestClient(web.app, raise_server_exceptions=False)


def test_the_web_version_answers(visitor):
    assert visitor.get("/api/health").json()["ok"]
    reply = visitor.post("/api/check", json={"text": "nothing useful"}).json()
    assert reply["problems"][0]["kind"] == "unknown order" and reply["ready"] == []


@pytest.mark.parametrize("body, status", [({"text": "x" * 20_001}, 422), ({"text": "x" * 100_000}, 413), ({}, 422), ({"text": None}, 422)])
def test_it_says_no_to_silly_requests(visitor, body, status):
    assert visitor.post("/api/check", json=body).status_code == status


def test_one_visitor_cannot_hammer_it(visitor):
    codes = [visitor.post("/api/check", json={"text": "hi"}).status_code for _ in range(32)]
    assert codes[:30] == [200] * 30 and codes[30:] == [429] * 2
    assert visitor.post("/api/check", json={"text": "hi"}, headers={"x-forwarded-for": "somebody else"}).status_code == 200


def test_when_it_breaks_it_writes_it_down_and_keeps_the_note_private(visitor, monkeypatch, caplog):
    monkeypatch.setattr(web, "read_note", lambda *a: 1 / 0)
    with caplog.at_level("INFO"):
        reply = visitor.post("/api/check", json={"text": "a private word"})
    assert reply.status_code == 500 and "ZeroDivisionError" in caplog.text
    assert "private" not in caplog.text and "Zero" not in reply.text


@pytest.mark.parametrize("nasty", ["(" * 5000, "a " * 9000, "PO-" * 5000, "| " * 9000, "1/" * 9000, "Ramipril " * 2000])
def test_a_nasty_note_does_not_hang_it(nasty):
    import time
    start = time.monotonic()
    compare(read_note(nasty, web.ORDERS), web.ORDERS, TODAY)
    assert time.monotonic() - start < 2


def test_real_photos_still_read():
    from PIL import Image
    from checker.photo import words
    text = words(Image.open(ROOT / "checker/page/PO-7008.jpg"))
    assert compare(read_note(text, web.ORDERS), web.ORDERS, TODAY)["problems"] == []


def test_the_page_comes_up_and_does_not_get_in_the_way_of_the_checks():
    visitor = TestClient(web.app)
    assert "delivery" in visitor.get("/").text.lower()
    assert visitor.get("/page.js").status_code == 200
    assert visitor.get("/api/health").json()["ok"]


def test_it_forgets_an_address_after_a_minute(visitor, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(web.time, "monotonic", lambda: now[0])
    visitor.post("/api/check", json={"text": "hi"}, headers={"x-forwarded-for": "1.1.1.1"})
    now[0] += 61
    visitor.post("/api/check", json={"text": "hi"}, headers={"x-forwarded-for": "2.2.2.2"})
    assert list(web.recent) == ["2.2.2.2"]


def test_the_page_only_sends_what_the_check_needs():
    """runs the filter from the page itself in node, on a note with people in it."""
    import json
    import shutil
    import subprocess
    if not shutil.which("node"):
        pytest.skip("needs node")
    script = (ROOT / "checker/page/page.js").read_text()
    start = script.index("const PEOPLE"); end = script.index("let turn")
    note = GOOD + "\nDriver Joe Bloggs 07700 900123\nReceived by A Person 4 Jan\nTel 01482 000000\njoe@example.com 1"
    sent = subprocess.run(["node", "-e", script[start:end] + f"console.log(onlyWhatIsNeeded({json.dumps(note)}))"], capture_output=True, text=True, check=True).stdout
    assert "Joe" not in sent and "Person" not in sent and "01482" not in sent and "@" not in sent
    assert kinds(sent) == kinds(GOOD) == []
