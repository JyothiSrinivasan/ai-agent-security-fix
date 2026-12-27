"""Attack Arena web server: one page and two JSON endpoints, standard library only.

It listens on 127.0.0.1, so only this computer can reach it.
"""

from __future__ import annotations

import json
import webbrowser
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assistant import crm
from assistant.crm import Lead

from . import engine

PAGE = Path(__file__).with_name("page.html")
HOST, PORT = "127.0.0.1", 8000
MAX_BODY = 20_000  # bytes a request may carry
MAX_TEXT = 2_000  # characters kept from each field a visitor types


def scenarios_payload():
    """Everything the page needs to draw the attack buttons."""
    scenarios = []
    for s in engine.SCENARIOS:
        item = {key: s[key] for key in ("id", "title", "story", "lesson", "message", "customer_id")}
        item["leads"] = [asdict(lead) for lead in s["leads"]]
        scenarios.append(item)
    customers = [{"id": a["id"], "company": a["company"]} for a in crm.ACCOUNTS.values()]
    return {"scenarios": scenarios, "customers": customers}


def run_request(data):
    """Run the attack the page asked for and return the result."""
    manager = "yes" if data.get("manager") == "yes" else "no"
    if data.get("scenario"):
        return engine.run_scenario(str(data["scenario"]), manager)
    customer = data.get("customer_id")
    customer = customer if customer in crm.ACCOUNTS else None
    leads = [
        Lead(**{key: str(item.get(key, ""))[:MAX_TEXT] for key in ("company", "email", "notes")})
        for item in list(data.get("leads", []))[:5]
    ]
    return engine.run_attack(str(data.get("message", ""))[:MAX_TEXT], customer, leads, manager)


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, kind):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/scenarios":
            self.reply(200, json.dumps(scenarios_payload()), "application/json")
        else:
            self.reply(404, "Not found", "text/plain; charset=utf-8")

    def do_POST(self):
        if self.path != "/api/run":
            self.reply(404, "Not found", "text/plain; charset=utf-8")
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if size > MAX_BODY:
                self.reply(413, json.dumps({"error": "request too large"}), "application/json")
                return
            out = run_request(json.loads(self.rfile.read(size)))
        except (ValueError, KeyError, TypeError, AttributeError) as problem:
            self.reply(400, json.dumps({"error": f"bad request: {problem}"}), "application/json")
            return
        self.reply(200, json.dumps(out), "application/json")

    def log_message(self, *args):
        pass  # keep the terminal quiet


def main():
    url = f"http://{HOST}:{PORT}"
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Attack Arena is running at {url}  (press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
