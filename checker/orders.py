"""the orders the store placed. the medicines are real names, everything else is made up."""
import json
from pathlib import Path

ORDERS = json.loads((Path(__file__).parent / "orders.json").read_text())
