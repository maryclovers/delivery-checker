"""runs the whole thing on one computer. uvicorn serve:app"""
from pathlib import Path

from fastapi.staticfiles import StaticFiles

from api.index import app

app.mount("/", StaticFiles(directory=Path(__file__).parent / "public", html=True))
