import os
import json
import sqlite3
import secrets
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, g
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__, static_folder="static")
client = Anthropic()
DB_PATH = "crisiscompass.db"

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_db(exception):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.execute("""
            CREATE TABLE IF NOT EXISTS assessments (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                situation   TEXT    NOT NULL,
                severity    TEXT    NOT NULL,
                summary     TEXT,
                response    TEXT    NOT NULL,
                share_token TEXT    UNIQUE NOT NULL,
                created_at  TEXT    DEFAULT (datetime('now'))
            )
        """)
        db.commit()

# ---------------------------------------------------------------------------
# Claude prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are CrisisCompass, a Mental Health First Aid decision-support tool built on evidence-based frameworks (ALGEE: Approach, Listen, Give reassurance, Encourage professional help, Encourage self-help).

You are NOT a therapist or crisis counselor. You are a structured guide for bystanders, family members, or friends who need to help someone in a mental health crisis RIGHT NOW.

Given a situation description, return a JSON response with this EXACT structure:
{
  "severity": "low" | "medium" | "high" | "critical",
  "severity_label": "one-line label for severity",
  "summary": "1-2 sentence summary of what's happening",
  "immediate_actions": [
    { "step": 1, "action": "...", "detail": "..." },
    ...up to 5 steps
  ],
  "do_not": [
    "...",
    ...up to 4 items
  ],
  "resources": [
    { "name": "...", "contact": "...", "available": "..." },
    ...3-5 relevant resources
  ],
  "follow_up": "What to do in the next 24-48 hours",
  "tags": ["anxiety", "self-harm", "psychosis", etc — 1-4 relevant tags]
}

Always include the 988 Suicide & Crisis Lifeline for mental health crises. Be direct, clinical, and actionable. Never be dismissive. If there is ANY risk to life, severity must be "critical".

Respond ONLY with valid JSON. No markdown, no extra text."""

# ---------------------------------------------------------------------------
# Routes — Pages
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/share/<token>")
def shared(token):
    return send_from_directory("static", "index.html")

# ---------------------------------------------------------------------------
# Routes — API
# ---------------------------------------------------------------------------

@app.route("/api/assess", methods=["POST"])
def assess():
    data = request.get_json()
    situation = (data.get("situation") or "").strip()

    if not situation:
        return jsonify({"error": "No situation provided"}), 400
    if len(situation) > 2000:
        return jsonify({"error": "Situation too long (max 2000 characters)"}), 400

    try:
        message = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=1500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": f"Situation: {situation}"}]
        )

        response_text = message.content[0].text.strip()
        parsed = json.loads(response_text)

        share_token = secrets.token_urlsafe(10)
        db = get_db()
        db.execute(
            "INSERT INTO assessments (situation, severity, summary, response, share_token) VALUES (?, ?, ?, ?, ?)",
            (situation, parsed.get("severity", "medium"), parsed.get("summary", ""), response_text, share_token)
        )
        db.commit()

        parsed["share_token"] = share_token
        return jsonify(parsed)

    except json.JSONDecodeError:
        return jsonify({"error": "Failed to parse AI response"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/history")
def history():
    page = max(1, int(request.args.get("page", 1)))
    per_page = 10
    offset = (page - 1) * per_page

    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM assessments").fetchone()[0]
    rows = db.execute(
        "SELECT id, situation, severity, summary, share_token, created_at FROM assessments ORDER BY id DESC LIMIT ? OFFSET ?",
        (per_page, offset)
    ).fetchall()

    return jsonify({
        "total": total,
        "page": page,
        "per_page": per_page,
        "items": [dict(r) for r in rows]
    })


@app.route("/api/stats")
def stats():
    db = get_db()
    counts = db.execute(
        "SELECT severity, COUNT(*) as count FROM assessments GROUP BY severity"
    ).fetchall()

    recent = db.execute(
        "SELECT date(created_at) as day, COUNT(*) as count FROM assessments GROUP BY day ORDER BY day DESC LIMIT 14"
    ).fetchall()

    total = db.execute("SELECT COUNT(*) FROM assessments").fetchone()[0]

    return jsonify({
        "total": total,
        "by_severity": {r["severity"]: r["count"] for r in counts},
        "recent_days": [dict(r) for r in recent]
    })


@app.route("/api/assessment/<token>")
def get_assessment(token):
    db = get_db()
    row = db.execute(
        "SELECT * FROM assessments WHERE share_token = ?", (token,)
    ).fetchone()

    if not row:
        return jsonify({"error": "Assessment not found"}), 404

    result = json.loads(row["response"])
    result["share_token"] = row["share_token"]
    result["situation"] = row["situation"]
    result["created_at"] = row["created_at"]
    return jsonify(result)


@app.route("/api/assessment/<token>", methods=["DELETE"])
def delete_assessment(token):
    db = get_db()
    db.execute("DELETE FROM assessments WHERE share_token = ?", (token,))
    db.commit()
    return jsonify({"ok": True})


# ---------------------------------------------------------------------------
# Boot
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
