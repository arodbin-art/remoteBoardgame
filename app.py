from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# ======================
# BUILD INFO
# ======================
APP_VERSION = "1.2.5A"
BUILD_ID = "2025-12-15.0745"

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
    used = {c["stack_index"] for c in cards.values()}
    i = 0
    while i in used:
        i += 1
    return i


def compact_variable_indices():
    ordered = sorted(cards.values(), key=lambda c: c["stack_index"])
    for i, c in enumerate(ordered):
        c["stack_index"] = i


def serialize():
    ordered = sorted(cards.values(), key=lambda c: c["stack_index"])
    return {
        "cards": ordered,
        "mode": mode,
        "version": APP_VERSION,
        "build_id": BUILD_ID
    }


# ======================
# ROUTES
# ======================
@app.route("/")
def index():
    return render_template("cardgui.html")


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
        "y": None
    }

    return jsonify(serialize())


@app.route("/api/update_position", methods=["POST"])
def update_position():
    data = request.get_json(force=True)
    cid = data.get("id")

    if cid not in cards:
        return jsonify({"error": "bad id"}), 400

    # Allow null to mean "unplaced" (back to bottom row)
    x = data.get("x", None)
    y = data.get("y", None)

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

    for cid in ids:
        cards.pop(cid, None)

    if mode == "variable":
        compact_variable_indices()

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
    app.run(port=5000, debug=True)
