import requests
from flask import Flask, jsonify

from .store import load, save

app = Flask(__name__)


@app.get("/inventory/<sku>")
def get_item(sku):
    item = load(sku)
    return jsonify({"sku": sku, "stock_level": item.stock_level, "reorder_point": item.reorder_point})


def refresh_reorder_point(sku):
    # Expensive items are reordered later.
    tier = requests.get(f"http://pricing/price/{sku}", timeout=2).json()["price_tier"]
    item = load(sku)
    item.reorder_point = 5 if tier == "scarce" else 50
    save(item)
