"""Private mode: the same reading as the AI reader, by an AI that runs on this computer.

Works with a local server that speaks the OpenAI chat format (tested with Magnitude).
The invoice can only go to this computer: other addresses are refused, proxies are ignored
and redirects are not followed."""
from __future__ import annotations

import base64
import json
import re
import urllib.request
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlsplit

from invoice_robot.reader.ai import PROMPT, AIReader, parse_ai_json

READ_SECONDS = 100  # a receipt takes about 10 s
TRIES = 2           # when memory is low, the server can refuse a request or leave it without an answer
MAX_TOKENS = 2000   # a long receipt needs about 700
BLANK_LINES = "\\n" * 4  # as written inside JSON; a small model can repeat them without end


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)


def is_local(url: str) -> bool:
    """True only for an address on this computer."""
    try:
        parts = urlsplit(url)
        return parts.scheme == "http" and parts.hostname in {"127.0.0.1", "localhost", "::1"}
    except ValueError:
        return False


def local_ready(url: str, model: str) -> bool:
    """Is the local AI running, with this model, and able to look at images?"""
    if not is_local(url):
        return False
    try:
        with _opener.open(f"{url}/models", timeout=1) as response:
            found = next((m for m in json.load(response)["data"] if m["id"] == model), None)
        return found is not None and "image" in found["architecture"]["input_modalities"]
    except (OSError, HTTPException, ValueError, KeyError, TypeError):
        return False


def close_cut_answer(text: str) -> str:
    """raw_text comes last. When the answer stops inside it, close it, so the amounts already read are kept."""
    if parse_ai_json(text) is not None or '"raw_text"' not in text:
        return text
    return re.sub(r"(?:\\n|\\u[0-9a-fA-F]{0,3}|\\|\s)+$", "", text) + '"}'


class LocalReader(AIReader):
    def __init__(self, url: str, model: str):
        if not is_local(url):
            raise ValueError("Private mode only accepts an address on this computer")
        super().__init__(client=None, model=model)
        self.url = url

    def _ask(self, png_bytes: bytes) -> str:
        image = "data:image/png;base64," + base64.b64encode(png_bytes).decode()
        body = json.dumps({
            "model": self.model, "temperature": 0, "max_tokens": MAX_TOKENS, "stop": [BLANK_LINES],
            "reasoning_effort": "none",  # thinking would use up the space for the answer
            "response_format": {"type": "json_object"},
            "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": image}},
                                                      {"type": "text", "text": PROMPT}]}],
        }).encode()
        request = urllib.request.Request(f"{self.url}/chat/completions", body, {"Content-Type": "application/json"})
        for attempt in range(1, TRIES + 1):
            try:
                with _opener.open(request, timeout=READ_SECONDS) as response:
                    return close_cut_answer(json.load(response)["choices"][0]["message"]["content"])
            except (TimeoutError, HTTPError) as error:
                busy = not isinstance(error, HTTPError) or error.code == 503
                if attempt == TRIES or not busy:
                    raise
