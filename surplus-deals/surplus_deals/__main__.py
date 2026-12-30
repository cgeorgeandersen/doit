"""python -m surplus_deals          open the deals page on this computer
python -m surplus_deals --save deals.html    write the page to a file and stop"""

from __future__ import annotations

import argparse
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import collect

DATA = Path(__file__).parent.parent / "data" / "listings.json"
lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def reply(self, code: int, body: str = "") -> None:
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        if self.path != "/":
            return self.reply(404)
        self.reply(200, collect.render(collect.load(DATA), live=True))

    def do_POST(self):
        # Other websites can't send this header here, so they can't trigger a refresh.
        if self.path != "/refresh" or self.headers.get("X-Surplus-Deals") != "1":
            return self.reply(404)
        with lock:
            collect.refresh(DATA)
        self.reply(200)

    def log_message(self, *args):
        pass


def main() -> None:
    args = argparse.ArgumentParser(prog="surplus_deals", description="Find government surplus deals ending soon.")
    args.add_argument("--save", type=Path, metavar="FILE", help="write the page to a file instead of opening it")
    args.add_argument("--port", type=int, default=8642)
    args.add_argument("--no-fetch", action="store_true", help="use the listings from last time")
    options = args.parse_args()
    if not options.no_fetch:
        print("Getting listings…")
        for problem in collect.refresh(DATA)["problems"]:
            print("!", problem)
    if options.save:
        options.save.write_text(collect.render(collect.load(DATA), live=False))
        print("Saved", options.save)
        return
    server, address = ThreadingHTTPServer(("127.0.0.1", options.port), Handler), f"http://localhost:{options.port}"
    print(f"{address}  (Ctrl+C to stop)")
    webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
