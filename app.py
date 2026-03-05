import os
from flask import Flask, request, jsonify, send_from_directory
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__, static_folder="static")
client = Anthropic()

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
  "follow_up": "What to do in the next 24-48 hours"
}

Always include the 988 Suicide & Crisis Lifeline for mental health crises. Be direct, clinical, and actionable. Never be dismissive. If there is ANY risk to life, severity must be "critical".

Respond ONLY with valid JSON. No markdown, no extra text."""

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/api/assess", methods=["POST"])
def assess():
    data = request.get_json()
    situation = data.get("situation", "").strip()

    if not situation:
        return jsonify({"error": "No situation provided"}), 400

    if len(situation) > 2000:
        return jsonify({"error": "Situation too long (max 2000 characters)"}), 400

    try:
        message = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=1500,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"Situation: {situation}"
                }
            ]
        )

        import json
        response_text = message.content[0].text.strip()
        parsed = json.loads(response_text)
        return jsonify(parsed)

    except json.JSONDecodeError:
        return jsonify({"error": "Failed to parse response"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)
