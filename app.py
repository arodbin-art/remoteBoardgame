from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import subprocess
from datetime import datetime, timezone, timedelta
import os

app = Flask(__name__)
CORS(app)

# ======================
# ENV / MODE
# ======================
DEV_MODE = os.getenv("DEV_MODE", "false").lower() == "true"
FORCE_VERSION_BUMP = os.getenv("FORCE_VERSION_BUMP", "false").lower() == "true"

# ======================
# BUILD / VERSION INFO
# ======================
def git_version():
    try:
        return subprocess.check_output(
            ["git", "describe", "--tags", "--dirty", "--always"],
            stderr=subprocess.DEVNULL
        ).decode().strip()
    except Exception:
        return "dev"

def build_time():
    # Use the server's local timezone (works without tzdata on Windows); fall back to UTC.
    try:
        local = datetime.now().astimezone()
        # Include seconds so a quick restart still changes BUILD_ID.
        return local.strftime("%Y-%m-%d %H:%M:%S %Z")
    except Exception:
        return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

APP_VERSION = git_version()
if FORCE_VERSION_BUMP:
    APP_VERSION = f"{APP_VERSION}-{int(datetime.now(timezone.utc).timestamp())}"
BUILD_ID = build_time()

# ======================
# STATE
# ======================
cards = {}
next_id = 1
mode = "fixed"  # fixed | variable

# ======================
# HELPERS
# ======================
def first_free_slot():
    used = {c["stack_index"] for c in cards.values() if not c.get("pending")}
    i = 0
    while i in used:
        i += 1
    return i

def compact_variable_indices():
    ordered = sorted(
        [c for c in cards.values() if not c.get("pending")],
        key=lambda c: c["stack_index"]
    )
    for i, c in enumerate(ordered):
        c["stack_index"] = i

def serialize():
    ordered = sorted(cards.values(), key=lambda c: c["stack_index"])
    return {
        "cards": ordered,
        "mode": mode,
        "version": APP_VERSION ,
        "build_id": BUILD_ID,
        "dev_mode": DEV_MODE
    }

# ======================
# ROUTES x
# ======================
@app.route("/")
def index():
    return render_template(
        "cardgui.html",
        gui_version=APP_VERSION,
        gui_build_id=BUILD_ID,
    )

@app.route("/remote")
def remote():
    return render_template(
        "cardgui.html",
        gui_version=APP_VERSION,
        gui_build_id=BUILD_ID,
    )

@app.route("/local")
def local():
    return render_template(
        "localgui.html",
        gui_version=APP_VERSION,
        gui_build_id=BUILD_ID,
    )

@app.route("/api/state")
def state():
    return jsonify(serialize())

@app.route("/api/set_mode", methods=["POST"])
def set_mode():
    global mode
    data = request.get_json(force=True)
    m = data.get("mode")

    if m not in ("fixed", "variable"):
        return jsonify({"error": "invalid mode"}), 400

    mode = m
    if mode == "variable":
        compact_variable_indices()

    return jsonify(serialize())

@app.route("/api/add_card", methods=["POST"])
def add_card():
    global next_id
    data = request.get_json(force=True)
    card_type = data.get("type")

    if not card_type:
        return jsonify({"error": "missing type"}), 400

    cid = next_id
    next_id += 1

    idx = first_free_slot() if mode == "fixed" else len(cards)

    cards[cid] = {
        "id": cid,
        "type": card_type,
        "stack_index": idx,
        "x": None,
        "y": None,
        "pending": False,
        "rejected": False,
    }

    return jsonify(serialize())

@app.route("/api/update_position", methods=["POST"])
def update_position():
    data = request.get_json(force=True)
    cid = data.get("id")

    if cid not in cards:
        return jsonify({"error": "bad id"}), 400

    x = data.get("x")
    y = data.get("y")

    if x is None or y is None:
        cards[cid]["x"] = None
        cards[cid]["y"] = None
    else:
        cards[cid]["x"] = int(x)
        cards[cid]["y"] = int(y)

    return jsonify(serialize())

@app.route("/api/turn_in", methods=["POST"])
def turn_in():
    data = request.get_json(force=True)
    ids = set(data.get("ids", []))

    # Reset rejection flags when a new turn-in occurs
    for c in cards.values():
        c["rejected"] = False

    for cid in ids:
        card = cards.get(cid)
        if not card:
            continue
        card["pending"] = True
        card["rejected"] = False
        card["x"] = None
        card["y"] = None

    if mode == "variable":
        compact_variable_indices()

    return jsonify(serialize())


@app.route("/api/turn_in_cancel", methods=["POST"])
def turn_in_cancel():
    data = request.get_json(force=True)
    ids = set(data.get("ids", []))

    for cid in ids:
        card = cards.get(cid)
        if not card:
            continue
        card["pending"] = False
        card["rejected"] = False
        card["x"] = None
    # Repack indices after releasing pending cards
    if mode == "fixed":
        idx = 0
        for c in sorted([c for c in cards.values() if not c.get("pending")], key=lambda c: c["id"]):
            c["stack_index"] = idx
            idx += 1
    else:
        compact_variable_indices()
    return jsonify(serialize())


@app.route("/api/turn_in_accept", methods=["POST"])
def turn_in_accept():
    data = request.get_json(force=True)
    ids = set(data.get("ids", []))
    if not ids:
        ids = {c["id"] for c in cards.values() if c.get("pending")}

    for cid in ids:
        cards.pop(cid, None)
    if mode == "variable":
        compact_variable_indices()
    return jsonify(serialize())


@app.route("/api/turn_in_reject", methods=["POST"])
def turn_in_reject():
    data = request.get_json(force=True)
    ids = set(data.get("ids", []))
    if not ids:
        ids = {c["id"] for c in cards.values() if c.get("pending")}
    for cid in ids:
        card = cards.get(cid)
        if not card:
            continue
        card["rejected"] = True
        card["pending"] = True
    return jsonify(serialize())

@app.route("/api/reset", methods=["POST"])
def reset():
    global cards, next_id, mode
    cards = {}
    next_id = 1
    mode = "fixed"
    return jsonify(serialize())

@app.route("/favicon.ico")
def favicon():
    return "", 204

if __name__ == "__main__":
    app.run(
        port=5000,
        debug=DEV_MODE,
        use_reloader=False
    )
