import os
import psycopg
from flask import Flask, render_template_string

app = Flask(__name__)
DATABASE_URL = os.environ["DATABASE_URL"]
PAGE = """<!doctype html><title>Voting results</title><h1>Results</h1>
<ul>{% for row in votes %}<li>{{ row.option_id|title }}: {{ row.count }}</li>{% endfor %}</ul>
<p><a href="/">Return</a></p>"""

@app.get("/")
def index():
    with psycopg.connect(DATABASE_URL) as conn:
        votes = conn.execute("SELECT option_id, count FROM votes ORDER BY option_id").fetchall()
    return render_template_string(PAGE, votes=[{"option_id": r[0], "count": r[1]} for r in votes])

@app.get("/healthz")
def health():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
