# CrisisCompass — Mental Health First Aid Navigator

**CrisisCompass** is an AI-powered decision-support tool for bystanders, family members, and friends who need to help someone in a mental health crisis — right now.

It is NOT a chatbot or therapy replacement. It is a structured, evidence-based first aid guide built on the [ALGEE framework](https://www.mentalhealthfirstaid.org/) (Mental Health First Aid).

---

## The Problem

When someone we love is in a mental health crisis, most of us freeze. We don't know:
- How serious it is
- What to say (and what NOT to say)
- When to call for help
- What resources to use

This costs lives. CrisisCompass fixes that.

## What It Does

Describe the situation in plain language → get:

- **Severity assessment** (Low / Medium / High / Critical)
- **Step-by-step immediate action plan**
- **"Do NOT do this" list** (common mistakes that make things worse)
- **Relevant crisis resources** with contact info
- **24-48 hour follow-up guidance**

## Stack

- Python + Flask
- Claude claude-opus-4-6 (Anthropic)
- Vanilla HTML/CSS/JS (zero dependencies frontend)

## Setup

```bash
# 1. Clone the repo
git clone https://github.com/yourusername/crisiscompass
cd crisiscompass

# 2. Install dependencies
pip3 install flask anthropic python-dotenv

# 3. Add your API key
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

# 4. Run
python3 app.py
```

Open [http://localhost:5000](http://localhost:5000)

## Disclaimer

This tool is for educational and first-aid support purposes only. It does not replace professional mental health care or emergency services.

- **Emergency**: Call 911
- **Crisis Line**: Call or text 988 (Suicide & Crisis Lifeline)
- **Crisis Text Line**: Text HOME to 741741

---

Built with Claude claude-opus-4-6 by Anthropic.
