import requests
from flask import Flask, jsonify

app = Flask(__name__)


@app.get("/price/<sku>")
def price(sku):
    stock = requests.get(f"http://inventory/inventory/{sku}", timeout=2).json().get("stock_level", 0)
    tier = "scarce" if stock < 10 else "normal"
    return jsonify({"sku": sku, "price_tier": tier, "multiplier": 1.4 if tier == "scarce" else 1.0})
