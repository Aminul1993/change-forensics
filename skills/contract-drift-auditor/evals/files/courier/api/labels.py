from .config import CONFIG


def render_label(shipment):
    fmt = CONFIG["labels"]["format"]
    dpi = CONFIG["labels"].get("dpi", 203)
    paper = CONFIG["labels"].get("paper_size", "A6")
    return {"format": fmt, "dpi": dpi, "paper": paper, "tracking_code": shipment["tracking_code"]}
