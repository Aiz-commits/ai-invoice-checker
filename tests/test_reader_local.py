"""Private mode: a real small web server on this computer plays the local AI."""
import base64
import io
import json
import threading
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from PIL import Image

from invoice_robot.reader.ai import PROMPT
from invoice_robot.reader.local import LocalReader, is_local, local_ready

GOOD = {"supplier": "SARL Atlas", "invoice_number": "F-1", "date": "14/03/2026", "ht": "1 000,00",
        "tva": "200,00", "ttc": "1 200,00", "vat_rate": "20", "currency": "MAD", "country": "MA",
        "raw_text": "SARL Atlas Facture F-1 HT 1 000,00 TVA 200,00 Total TTC 1 200,00"}


class FakeAI:
    """Answers like Magnitude and remembers what it was asked."""

    def __init__(self):
        self.models = [{"id": "small-model", "architecture": {"input_modalities": ["text", "image"]}}]
        self.reply, self.redirect, self.asked, self.busy = json.dumps(GOOD), None, [], 0
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def _send(self, data):
                body = json.dumps(data).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                self._send({"data": outer.models})

            def do_POST(self):
                outer.asked.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                if outer.busy:
                    outer.busy -= 1
                    self.send_error(503)
                    return
                if outer.redirect:
                    self.send_response(307)
                    self.send_header("Location", outer.redirect)
                    self.end_headers()
                    return
                self._send({"choices": [{"message": {"content": outer.reply}, "finish_reason": "stop"}]})

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


@pytest.fixture
def ai():
    fake = FakeAI()
    yield fake
    fake.server.shutdown()
    fake.server.server_close()


@pytest.fixture
def png(tmp_path):
    path = tmp_path / "page.png"
    Image.new("RGB", (40, 30), "white").save(path)
    return path


def test_reads_an_invoice_and_sends_the_image(ai, png):
    inv = LocalReader(ai.url, "small-model").read(png)
    assert inv.read_ok and inv.ttc == Decimal("1200.00") and inv.supplier == "SARL Atlas"
    [question] = ai.asked
    assert question["model"] == "small-model" and question["reasoning_effort"] == "none"
    url = next(p["image_url"]["url"] for p in question["messages"][0]["content"] if p["type"] == "image_url")
    assert Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).size == (40, 30)


def test_bad_answer_is_asked_again_once_then_marked_unread(ai, png):
    ai.reply = "sorry"
    assert LocalReader(ai.url, "small-model").read(png).read_ok is False
    assert len(ai.asked) == 2


@pytest.mark.parametrize("tail", ["", "\\n\\n\\n", "\\", "\\u00"])
def test_an_answer_cut_inside_the_text_keeps_its_amounts(ai, png, tail):
    ai.reply = json.dumps(GOOD)[:-20] + tail  # raw_text comes last and never ends
    inv = LocalReader(ai.url, "small-model").read(png)
    assert inv.read_ok and inv.ttc == Decimal("1200.00")
    assert inv.source_text.startswith("SARL Atlas Facture")
    assert len(ai.asked) == 1


def test_a_busy_server_is_asked_again_once(ai, png):
    ai.busy = 1
    assert LocalReader(ai.url, "small-model").read(png).read_ok
    ai.busy = 2
    with pytest.raises(OSError):
        LocalReader(ai.url, "small-model").read(png)


def test_an_answer_cut_before_the_text_is_not_trusted(ai, png):
    ai.reply = '{"supplier": "SARL Atlas", "ttc": "1 2'
    assert LocalReader(ai.url, "small-model").read(png).read_ok is False


def test_same_question_as_gemini_and_a_stop_for_endless_blank_lines(ai, png):
    LocalReader(ai.url, "small-model").read(png)
    question = ai.asked[0]
    text = next(p["text"] for p in question["messages"][0]["content"] if p["type"] == "text")
    assert text == PROMPT
    assert question["stop"] == ["\\n" * 4]  # as written inside JSON: backslash + n


@pytest.mark.parametrize("url", ["http://127.0.0.1:10100/v1", "http://localhost:10100/v1", "http://[::1]:10100/v1"])
def test_addresses_on_this_computer_are_accepted(url):
    assert is_local(url)


@pytest.mark.parametrize("url", ["https://api.example.com/v1", "http://192.168.1.20:10100/v1", "http://127.0.0.1.example.com/v1",
                                 "http://localhost@example.com/v1", "http://localhost.example.com", "", "not a url"])
def test_any_other_address_is_refused(url):
    assert not is_local(url)
    assert not local_ready(url, "small-model")
    with pytest.raises(ValueError):
        LocalReader(url, "small-model")


def test_a_proxy_never_sees_the_invoice(ai, png, monkeypatch):
    for name in ("http_proxy", "HTTP_PROXY", "all_proxy", "ALL_PROXY"):
        monkeypatch.setenv(name, "http://127.0.0.1:9")  # nothing answers there: using it would fail
    monkeypatch.setenv("no_proxy", "")
    assert LocalReader(ai.url, "small-model").read(png).read_ok


def test_a_redirect_is_not_followed(ai, png):
    other = FakeAI()
    try:
        ai.redirect = other.url + "/chat/completions"
        with pytest.raises(OSError):
            LocalReader(ai.url, "small-model").read(png)
        assert other.asked == []
    finally:
        other.server.shutdown()
        other.server.server_close()


def test_ready_only_when_the_model_is_there_and_can_see_images(ai):
    assert local_ready(ai.url, "small-model")
    assert not local_ready(ai.url, "another-model")
    ai.models = [{"id": "small-model", "architecture": {"input_modalities": ["text"]}}]
    assert not local_ready(ai.url, "small-model")


def test_not_ready_when_nothing_answers():
    assert not local_ready("http://127.0.0.1:9/v1", "small-model")
