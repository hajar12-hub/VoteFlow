import os
import requests
from flask import Flask, redirect, render_template_string, request, url_for

app = Flask(__name__)
PROCESSOR = os.getenv("VOTE_PROCESSOR_URL", "http://localhost:3000")
RESULTS_SERVICE = os.getenv("RESULTS_SERVICE_URL", "http://result:5000")
PAGE = """<!doctype html><title>Cast a vote</title><h1>Which do you prefer?</h1>
{% if error %}<p role="alert">{{ error }}</p>{% endif %}
<form method="post" action="/vote"><button name="option" value="cats">Cats</button>
<button name="option" value="dogs">Dogs</button></form><p><a href="/results">See results</a></p>"""

@app.get("/")
def index():
    return render_template_string(PAGE, error=None)

@app.post("/vote")
def vote():
    option = request.form.get("option", "")
    if option not in {"cats", "dogs"}:
        return render_template_string(PAGE, error="Choose a listed option."), 400
    try:
        response = requests.post(f"{PROCESSOR}/votes", json={"option": option}, timeout=3)
        response.raise_for_status()
    except requests.RequestException:
        return render_template_string(PAGE, error="Vote service is temporarily unavailable."), 503
    return redirect("/", code=303)

@app.get("/results")
def results():
    try:
        response = requests.get(f"{RESULTS_SERVICE}/", timeout=3)
        return response.content, response.status_code, {"Content-Type": response.headers.get("Content-Type", "text/html; charset=utf-8")}
    except requests.RequestException:
        return "Results service is temporarily unavailable.", 503

@app.get("/healthz")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
