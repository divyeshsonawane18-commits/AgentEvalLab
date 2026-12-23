"""Real browser integration test against synthetic local HTML only."""
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from agentevallab.release import run_browser

pytestmark = pytest.mark.skipif(
    os.environ.get("AGENTEVAL_BROWSER_FIXTURE") != "1",
    reason="Browser fixture job requires installed Playwright engines",
)

TRAIN = """<!doctype html><html lang="en"><head><meta name="viewport" content="width=device-width, initial-scale=1"><title>Train fixture</title></head>
<body><div id="locationDialog"><button id="skipLocation" onclick="this.parentElement.hidden=true">Not now</button></div>
<main id="map"><label for="search">Search trains by number or name</label>
<input id="search" role="combobox" aria-expanded="false">
<button onclick="document.querySelector('#exploreSearch').hidden=false">Stations</button>
<input id="exploreSearch" hidden aria-label="Filter stations"></main></body></html>"""
FUN = """<!doctype html><html lang="en"><head><meta name="viewport" content="width=device-width, initial-scale=1"><title>Fun fixture</title></head>
<body><main><h1>FunLearn test</h1><a href="#lesson" onclick="document.querySelector('#lesson').hidden=false">Start the Monsoon journey</a>
<section id="lesson" hidden><button id="prev-step" disabled onclick="this.disabled=true">Previous</button>
<button id="next-step" onclick="document.querySelector('#prev-step').disabled=false">Continue</button></section></main></body></html>"""


@pytest.mark.parametrize("product,html", [("trainmap", TRAIN), ("funlearn", FUN)])
def test_browser_matrix_against_local_fixture(product, html):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode())

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        results = run_browser(product, f"http://127.0.0.1:{server.server_port}", "release")
        assert len(results) == 25
        assert all(row.status == "PASS" for row in results), results
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
