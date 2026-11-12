"""Exercise general transport diagnostics with mocked requests only."""

from __future__ import annotations

import errno
import io
import json
import socket
import ssl
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from spo_legal.__main__ import main
from spo_legal.models.contracts import (
    CompletionFailure,
)
from spo_legal.models.adapters.gemini.client import (
    Gemini,
    build_request,
)
from spo_legal.models.adapters.gemini.settings import (
    Settings,
)
from spo_legal.models.transport import (
    classify_transport,
)
from spo_legal.execution.runners.case import execute

SECRET = "NEVER_EXPOSE_SECRET"


class SafeTransportClassification(unittest.TestCase):
    def test_nested_known_causes_and_numeric_codes_are_classified_without_messages(
        self,
    ):
        certificate = ssl.SSLCertVerificationError(1, SECRET)
        certificate.verify_code = 20
        windows = OSError(SECRET)
        windows.winerror = 10061
        cases = [
            (
                ConnectionRefusedError(errno.ECONNREFUSED, SECRET),
                "connection_refused",
                False,
            ),
            (windows, "connection_refused", False),
            (socket.gaierror(socket.EAI_NONAME, SECRET), "dns_failure", False),
            (socket.gaierror(socket.EAI_AGAIN, SECRET), "dns_failure", True),
            (certificate, "tls_certificate_failure", False),
            (ssl.SSLError(1, SECRET), "tls_failure", False),
            (TimeoutError(SECRET), "timeout", True),
            (OSError(errno.ENETUNREACH, SECRET), "network_unreachable", False),
            (ValueError(SECRET), "invalid_request", False),
            (URLError(SECRET), "transport_failure", True),
        ]
        for error, category, retryable in cases:
            with self.subTest(category=category):
                diagnostic = classify_transport(URLError(URLError(error)))
                self.assertEqual(diagnostic["category"], category)
                self.assertEqual(diagnostic["retryable"], retryable)
                self.assertNotIn(SECRET, json.dumps(diagnostic))
        self.assertEqual(classify_transport(certificate)["verify_code"], 20)
        self.assertEqual(classify_transport(windows)["winerror"], 10061)

    def test_non_numeric_attributes_and_cyclic_wrappers_are_safe(self):
        error = OSError(SECRET)
        error.errno = SECRET
        error.winerror = SECRET
        self.assertEqual(
            classify_transport(error),
            {"category": "transport_failure", "retryable": True},
        )
        wrapper = URLError(SECRET)
        wrapper.reason = wrapper
        self.assertEqual(classify_transport(wrapper)["category"], "transport_failure")

    def test_permanent_causes_are_not_retried_and_transient_attempts_stay_bounded(self):
        cases = [
            (ConnectionRefusedError(errno.ECONNREFUSED, SECRET), 1),
            (ssl.SSLCertVerificationError(1, SECRET), 1),
            (ssl.SSLError(1, SECRET), 1),
            (ValueError(SECRET), 1),
            (TimeoutError(SECRET), 2),
            (URLError(SECRET), 2),
        ]
        for error, attempts in cases:
            with (
                self.subTest(error_type=type(error).__name__),
                patch(
                    "spo_legal.models.adapters.gemini.client.urlopen", side_effect=URLError(error)
                ) as opened,
                patch("spo_legal.models.adapters.gemini.client.time.sleep") as slept,
            ):
                with self.assertRaises(CompletionFailure) as raised:
                    Gemini(Settings((SECRET, "SECOND_PRIVATE_KEY"))).complete(
                        build_request("system", "input", output_mode="json"),
                        "fixed-model",
                    )
            self.assertEqual(opened.call_count, attempts)
            self.assertEqual(slept.call_count, attempts - 1)
            self.assertEqual(len(raised.exception.attempts), attempts)
            self.assertNotIn(SECRET, json.dumps(raised.exception.diagnostic()))
            for call in opened.call_args_list:
                self.assertIn("/models/fixed-model:", call.args[0].full_url)

    def test_http_transient_retry_still_works_without_model_or_route_fallback(self):
        def unavailable(*args, **kwargs):
            raise HTTPError(
                "https://example.invalid", 503, SECRET, {}, io.BytesIO(SECRET.encode())
            )

        with (
            patch("spo_legal.models.adapters.gemini.client.urlopen", side_effect=unavailable) as opened,
            patch("spo_legal.models.adapters.gemini.client.time.sleep") as slept,
        ):
            with self.assertRaises(CompletionFailure) as raised:
                Gemini(Settings((SECRET,))).complete(
                    build_request("system", "input", output_mode="schema"),
                    "fixed-model",
                )
        self.assertEqual(raised.exception.category, "http_503")
        self.assertEqual(opened.call_count, 2)
        slept.assert_called_once()
        self.assertNotIn(SECRET, json.dumps(raised.exception.diagnostic()))


class FailureReporting(unittest.TestCase):
    def test_cli_retains_request_and_reports_safe_actionable_transport_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            packet = root / "packet.json"
            packet.write_text(
                json.dumps({"passages": [{"id": "p", "text": "unsur terpenuhi"}]}),
                encoding="utf-8",
            )
            settings = Settings((SECRET,), "translator-model", "verbalizer-model")
            error = URLError(ConnectionRefusedError(errno.ECONNREFUSED, SECRET))
            with (
                patch("spo_legal.models.adapters.gemini.runtime.load_settings", return_value=settings),
                patch("spo_legal.models.adapters.gemini.client.urlopen", side_effect=error) as opened,
                patch("sys.stdout", new=io.StringIO()) as output,
            ):
                code = main(
                    [
                        "run",
                        "--packet",
                        str(packet),
                        "--provider",
                        "gemini",
                        "--output-dir",
                        str(root / "runs"),
                    ]
                )
            self.assertEqual(code, 2)
            summary = json.loads(output.getvalue())
            self.assertEqual(summary["category"], "connection_refused")
            self.assertIn("proxy settings", summary["hint"])
            self.assertNotIn(SECRET, output.getvalue())
            opened.assert_called_once()
            run = Path(summary["output_dir"])
            self.assertTrue((run / "02_translation/request.json").exists())
            failure = json.loads((run / "failure.json").read_text(encoding="utf-8"))
            self.assertEqual(failure["stage"], "translator")
            self.assertEqual(
                failure["attempts"][0]["transport"]["errno"], errno.ECONNREFUSED
            )
            self.assertNotIn(SECRET, json.dumps(failure))
            self.assertFalse((run / "04_verbalization/input.json").exists())

    def test_invalid_supplied_core_stops_before_credentials_or_network(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            core = root / "core.json"
            core.write_text(
                json.dumps(
                    {
                        "objects": {},
                        "statements": [{"id": "s", "spo": ["missing", "ada", None]}],
                        "groups": [],
                    }
                ),
                encoding="utf-8",
            )
            with (
                patch("spo_legal.models.adapters.gemini.runtime.load_settings") as loaded,
                patch("spo_legal.models.adapters.gemini.client.urlopen") as opened,
            ):
                result = execute(
                    provider="gemini",
                    output_dir=root / "runs",
                    representation_file=core,
                    verbalize_only=True,
                )
            self.assertEqual(result.failure_category, "invalid_representation")
            self.assertIn("02_translation/validation.json", result.failure_hint)
            loaded.assert_not_called()
            opened.assert_not_called()


if __name__ == "__main__":
    unittest.main()
