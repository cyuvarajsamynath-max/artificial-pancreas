import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify, g

DB = "ap.db"
app = Flask(__name__)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_):
    db = g.pop("db", None)
    if db:
        db.close()


def init_db():
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS readings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        time TEXT, glucose REAL, heart_rate REAL, temperature REAL,
        activity REAL, predicted_30 REAL, predicted_60 REAL,
        insulin_dose REAL, alert TEXT)""")
    con.commit()
    con.close()


@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resp


@app.post("/data")
def post_data():
    d = request.get_json(force=True)
    db = get_db()
    db.execute(
        "INSERT INTO readings (time, glucose, heart_rate, temperature, activity) VALUES (?,?,?,?,?)",
        (datetime.now().isoformat(timespec="seconds"), d["glucose"],
         d["heart_rate"], d["temperature"], d["activity"]))
    db.commit()
    return jsonify(ok=True)


@app.post("/predict")
def post_predict():
    """Used later by the LSTM + PID script to update the latest row."""
    d = request.get_json(force=True)
    db = get_db()
    db.execute(
        "UPDATE readings SET predicted_30=?, predicted_60=?, insulin_dose=?, alert=? "
        "WHERE id=(SELECT MAX(id) FROM readings)",
        (d.get("predicted_30"), d.get("predicted_60"),
         d.get("insulin_dose"), d.get("alert")))
    db.commit()
    return jsonify(ok=True)


@app.get("/latest")
def latest():
    row = get_db().execute("SELECT * FROM readings ORDER BY id DESC LIMIT 1").fetchone()
    return jsonify(dict(row) if row else {})


@app.get("/history")
def history():
    n = int(request.args.get("limit", 100))
    rows = get_db().execute(
        "SELECT * FROM readings ORDER BY id DESC LIMIT ?", (n,)).fetchall()
    return jsonify([dict(r) for r in reversed(rows)])


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
