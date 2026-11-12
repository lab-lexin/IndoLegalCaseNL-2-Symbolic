"""Private HTTP readiness and metrics for an owned model-server process."""

from __future__ import annotations

import json
import os
import stat
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from spo_legal.serving.records import EngineError, owned_identity, read_json
from spo_legal.serving.resources import parse_metrics


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class OwnedEndpoint:
    """Connect only to the verified local supervisor's endpoint, never proxy credentials."""

    def __init__(self, server_run: Path):
        self.server_run = server_run.resolve()
        record = read_json(self.server_run / "server.json")
        if record.get("kind") != "spo_inference_server_v1" or not owned_identity(
            record.get("supervisor", {})
        ):
            raise EngineError("server_supervisor_identity_unverified")
        info = read_json(self.server_run / "endpoint.json")
        parsed = urlparse(info["base_url"])
        if parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or not parsed.port:
            raise EngineError("invalid_local_endpoint")
        key_file = Path(info["api_key_file"])
        attributes = key_file.stat()
        if attributes.st_uid != os.getuid() or stat.S_IMODE(attributes.st_mode) & 0o077:
            raise EngineError("credential_file_permissions_invalid")
        self._token = key_file.read_text(encoding="utf-8").strip()
        if not self._token:
            raise EngineError("empty_endpoint_credential")
        self.base_url = info["base_url"]
        self.root_url = self.base_url.removesuffix("/v1")
        self.model = info["model"]
        self._opener = build_opener(ProxyHandler({}), NoRedirect())

    def open(self, path: str, *, timeout: float = 5):
        request = Request(
            self.root_url + path,
            headers={
                "Authorization": "Bearer " + self._token,
                "Content-Type": "application/json",
            },
        )
        try:
            return self._opener.open(request, timeout=timeout)
        except HTTPError as error:
            raise EngineError("endpoint_http_" + str(error.code)) from error
        except (OSError, URLError, HTTPException) as error:
            raise EngineError("endpoint_transport_failure") from error

    def json(self, path: str, *, timeout: float = 5):
        with self.open(path, timeout=timeout) as response:
            try:
                return json.load(response)
            except (ValueError, UnicodeError) as error:
                raise EngineError("malformed_endpoint_json") from error

    def metrics(self) -> dict:
        with self.open("/metrics") as response:
            return parse_metrics(response.read(2 * 1024 * 1024).decode("utf-8"))
