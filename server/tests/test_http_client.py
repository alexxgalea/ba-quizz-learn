"""`UrllibClient` pe un server local: GET, PUT, PATCH, DELETE (cu corp) și POST, cu antetele și corpul cum le cere GitHub."""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from ba_server.http_client import HttpError, UrllibClient


class Echo(BaseHTTPRequestHandler):
    def _do(self):
        n = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(n) if n else b""
        out = json.dumps({"method": self.command, "path": self.path, "body": body.decode() or None, "ua": self.headers.get("user-agent"), "x": self.headers.get("x-test"), "ctype": self.headers.get("content-type")}).encode()
        code = 404 if self.path.startswith("/missing") else 204 if self.path.startswith("/empty") else 200
        self.send_response(code)
        if code != 204:
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(out)))
        self.end_headers()
        if code != 204:
            self.wfile.write(out)

    do_GET = do_PUT = do_PATCH = do_DELETE = do_POST = _do

    def log_message(self, *a):
        pass


@pytest.fixture
def base():
    srv = HTTPServer(("127.0.0.1", 0), Echo)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


@pytest.mark.parametrize("method", ["GET", "PUT", "PATCH", "DELETE", "POST"])
def test_every_method_reaches_the_server_with_its_headers_and_json_body(base, method):
    payload = None if method == "GET" else {"sha": "abc", "ț": 1}
    r = UrllibClient().request_json(method, f"{base}/x?ref=a", {"X-Test": "1"}, payload, 5)
    assert r.status == 200 and r.body["method"] == method and r.body["path"] == "/x?ref=a" and r.body["x"] == "1"
    assert (json.loads(r.body["body"]) if r.body["body"] else None) == payload
    assert (r.body["ctype"] == "application/json") == (payload is not None)


def test_a_non_2xx_answer_is_returned_not_raised_and_an_empty_body_is_none(base):
    assert UrllibClient().request_json("GET", f"{base}/missing", {}, None, 5).status == 404
    r = UrllibClient().request_json("DELETE", f"{base}/empty", {}, {"a": 1}, 5)
    assert (r.status, r.body) == (204, None)


def test_post_json_is_still_a_post(base):
    r = UrllibClient().post_json(f"{base}/p", {}, {"a": 1}, 5)
    assert r.body["method"] == "POST" and json.loads(r.body["body"]) == {"a": 1}


def test_an_unreachable_server_raises_http_error_without_the_address():
    with pytest.raises(HttpError) as e:
        UrllibClient().request_json("GET", "http://127.0.0.1:9/secret-path", {}, None, 1)
    assert "127.0.0.1" not in str(e.value) and "secret-path" not in str(e.value)
