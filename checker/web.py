"""the checker as a small web service. the photo is read on the visitor's own phone, and only the words come here.

it cannot run up a bill. nothing in here pays for anything, a request can only be so big, and one visitor can only ask so often.
"""
import json
import logging
import sys
import time
from collections import defaultdict, deque
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from checker.compare import compare
from checker.orders import ORDERS
from checker.read import read_note

BIGGEST = 20_000      # letters. a real note is under 2,000
ASKS, MINUTE = 30, 60
TODAY = date(2027, 1, 4)  # the made-up notes all arrived on this day, so the expiry dates stay sensible

log = logging.getLogger("delivery-checker")
logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
app = FastAPI(title="Delivery checker", docs_url="/api/docs", openapi_url="/api/openapi.json")
recent = defaultdict(deque)


def note_down(event, **details):
    """one line of json for each thing that happens. never the words on the note, only what became of it."""
    log.info(json.dumps({"event": event, **details}))


@app.middleware("http")
async def keep_an_eye(request: Request, call_next):
    start, visitor = time.monotonic(), (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "")).split(",")[0]
    if request.method == "POST":
        asks = recent[visitor]
        while asks and start - asks[0] > MINUTE:
            asks.popleft()
        if len(asks) >= ASKS:
            note_down("too many", path=request.url.path)
            return JSONResponse({"detail": "That is a lot of notes. Give it a minute and try again."}, status_code=429)
        asks.append(start)
        # an address is only needed for a minute, so anybody who has gone quiet is forgotten
        for other in [v for v, times in recent.items() if start - times[-1] > MINUTE]:
            del recent[other]
        if int(request.headers.get("content-length") or 0) > BIGGEST * 4:
            return JSONResponse({"detail": "That is too long to be a delivery note."}, status_code=413)
    try:
        response = await call_next(request)
    except Exception as problem:  # the visitor gets a sentence and i get the details
        note_down("broke", path=request.url.path, problem=type(problem).__name__, where=str(problem)[:200])
        return JSONResponse({"detail": "Something broke on my side. It has been written down."}, status_code=500)
    if request.url.path.startswith("/api"):
        note_down("asked", path=request.url.path, status=response.status_code, milliseconds=round((time.monotonic() - start) * 1000))
    return response


class Note(BaseModel):
    text: str = Field(max_length=BIGGEST)


@app.get("/api/health")
def health():
    return {"ok": True, "orders": len(ORDERS)}


@app.post("/api/check")
def check(note: Note):
    read = read_note(note.text, ORDERS)
    result = compare(read, ORDERS, TODAY)
    note_down("checked", matched=read["order"] in ORDERS, lines=len(read["rows"]), problems=len(result["problems"]))
    return {"order": read["order"], "lines": len(read["rows"]) + len(read["unread"]), **result}


# the page itself. this goes last, so it only gets what /api did not want
app.mount("/", StaticFiles(directory=Path(__file__).parent / "page", html=True))
