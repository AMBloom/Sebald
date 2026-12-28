"""Tests for Sebald 2.0 loopback-only FastAPI server and offline Dispatch Desk UI."""

from __future__ import annotations

import inspect
import logging
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from sebald_carriers import list_carriers
from sebald_core import __version__
from sebald_core.errors import VERIFICATION_FAILED_MESSAGE
from sebald_core.stego import PREAMBLE_SLOTS, capacity_table
from sebald_core.tokenize import extract_dispatch_body, tokenize
from sebald_web import LOOPBACK_HOST, app, main

WEB_DIR = Path(__file__).resolve().parent.parent / "src" / "sebald_web"
TEMPLATES_DIR = WEB_DIR / "templates"
STATIC_DIR = WEB_DIR / "static"


def _make_cover_prose(word_count: int, *, prefix: str = "") -> str:
    """Build deterministic innocent archival cover prose with ``word_count`` tokens."""
    seed_words = (
        "ledger",
        "folio",
        "lantern",
        "harbor",
        "window",
        "slate",
        "binder",
        "table",
        "timber",
        "cedar",
        "ink",
        "parcel",
        "clerk",
        "bell",
        "arch",
        "vault",
    )
    words = [seed_words[i % len(seed_words)] for i in range(word_count)]
    return f"{prefix}{' '.join(words)}."


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


class TestDiscoveryAndSecurityHeaders:
    def test_index_serves_html_with_security_headers(self, client: TestClient) -> None:
        resp = client.get("/")
        assert resp.status_code == 200
        assert "text/html" in resp.headers["content-type"]
        assert "V.F.D." in resp.text
        assert "default-src 'self'" in resp.headers["content-security-policy"]
        assert resp.headers["x-content-type-options"] == "nosniff"
        assert resp.headers["referrer-policy"] == "no-referrer"

    def test_health_endpoint(self, client: TestClient) -> None:
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok", "version": "1.2.0"}
        assert resp.json()["version"] == __version__

    def test_formats_endpoint_lists_all_registered_carriers(self, client: TestClient) -> None:
        resp = client.get("/api/formats")
        assert resp.status_code == 200
        formats = resp.json()["formats"]
        registered = list_carriers()
        assert len(formats) == len(registered) == 7

        by_hex = {item["carrier_hex"]: item for item in formats}
        assert set(by_hex) == {"0x00", "0x01", "0x02", "0x03", "0x04", "0x05", "0xfe"}
        for item in formats:
            assert {"carrier_id", "carrier_hex", "protocol_version", "protocol_hex", "slug", "name", "description", "aesthetic_tags", "requires_cover_text"} <= set(item)
            assert item["requires_cover_text"] is (item["carrier_id"] == 0xFE)
            expected_proto = "0x20" if item["carrier_id"] == 0xFE else "0x21"
            assert item["protocol_hex"] == expected_proto

    def test_capacity_endpoint_matches_core_table(self, client: TestClient) -> None:
        resp = client.get("/api/capacity")
        assert resp.status_code == 200
        tiers = resp.json()["tiers"]
        core_tiers = capacity_table()
        assert len(tiers) == len(core_tiers) == 4
        for api_tier, core_tier in zip(tiers, core_tiers, strict=True):
            assert api_tier["name"] == core_tier.name
            assert api_tier["max_plaintext_bytes"] == core_tier.max_plaintext_bytes
            assert api_tier["wire_bytes"] == core_tier.wire_bytes
            assert api_tier["payload_slots"] == core_tier.payload_slots
            assert api_tier["payload_pad_bits"] == core_tier.payload_pad_bits
            assert api_tier["total_slots"] == core_tier.total_slots
            assert api_tier["mean_words"] == core_tier.mean_words
            assert api_tier["worst_case_words"] == core_tier.worst_case_words

    @pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
    def test_cdn_backed_docs_disabled(self, client: TestClient, path: str) -> None:
        assert client.get(path).status_code == 404

    def test_encode_and_decode_routes_are_sync_functions(self) -> None:
        routes = {route.path: route.endpoint for route in app.routes if hasattr(route, "endpoint")}
        assert not inspect.iscoroutinefunction(routes["/api/encode"])
        assert not inspect.iscoroutinefunction(routes["/api/decode"])


class TestEncodeDecodeRoundTrips:
    @pytest.mark.parametrize(
        ("selector", "expected_id", "expected_slug"),
        [
            (0, 0x00, "neutral"),
            ("correspondence", 0x01, "correspondence"),
            ("0x02", 0x02, "field-log"),
            (3, 0x03, "playbill"),
            ("0x04", 0x04, "culinary"),
            ("manifest", 0x05, "manifest"),
        ],
    )
    def test_curated_carrier_round_trips(
        self,
        client: TestClient,
        fast_kdf: None,
        selector: int | str,
        expected_id: int,
        expected_slug: str,
    ) -> None:
        message = f"Archival notice via {expected_slug}."
        enc = client.post(
            "/api/encode",
            json={
                "plaintext": message,
                "passphrase": "night-clerk-harbor-ledger",
                "carrier_id": selector,
            },
        )
        assert enc.status_code == 200
        assert enc.headers["cache-control"] == "no-store"
        body = enc.json()
        assert body["telemetry"]["carrier_id"] == expected_id
        assert body["telemetry"]["carrier_slug"] == expected_slug
        assert body["telemetry"]["preamble_slot_count"] == PREAMBLE_SLOTS
        expected_bucket = 64 if len(message.encode("utf-8")) > 32 else 32
        assert body["telemetry"]["bucket_size"] == expected_bucket

        dec = client.post(
            "/api/decode",
            json={
                "dispatch_text": body["dispatch_text"],
                "passphrase": "night-clerk-harbor-ledger",
            },
        )
        assert dec.status_code == 200
        assert dec.headers["cache-control"] == "no-store"
        dec_body = dec.json()
        assert dec_body["plaintext"] == message
        assert dec_body["metadata"]["carrier_id"] == expected_id
        assert dec_body["metadata"]["carrier_slug"] == expected_slug
        assert dec_body["metadata"]["bucket_size"] == expected_bucket

    def test_custom_cover_round_trip_and_astral_emoji_highlight_spans(
        self,
        client: TestClient,
        fast_kdf: None,
    ) -> None:
        # Place astral-plane emoji before preamble and payload slots to verify
        # exact Python Unicode code-point span offsets.
        cover = _make_cover_prose(600, prefix="🧭 📜 🕯 ")
        enc = client.post(
            "/api/encode",
            json={
                "plaintext": "Meet near the harbor clock at dusk — ☃",
                "passphrase": "compass-iron-lantern-bell",
                "carrier_id": "0xFE",
                "cover_text": cover,
            },
        )
        assert enc.status_code == 200
        body = enc.json()
        dispatch_text: str = body["dispatch_text"]
        assert "🧭 📜 🕯" in dispatch_text

        highlights = body["slot_map"]["highlight_spans"]
        pre_pos = body["slot_map"]["preamble_positions"]
        pay_pos = body["slot_map"]["payload_positions"]
        tokens = tokenize(extract_dispatch_body(dispatch_text))

        assert len(highlights) == len(pre_pos) + len(pay_pos)
        expected_by_start: dict[int, str] = {}
        for span in highlights:
            sliced = dispatch_text[span["start"] : span["end"]]
            assert sliced.strip() != ""
            expected_by_start[span["start"]] = sliced.lower()

        preamble_spans = [s for s in highlights if s["kind"] == "preamble"]
        payload_spans = [s for s in highlights if s["kind"] == "payload"]
        assert len(preamble_spans) == len(pre_pos)
        assert len(payload_spans) == len(pay_pos)
        for pos, span in zip(pre_pos, preamble_spans, strict=True):
            assert dispatch_text[span["start"] : span["end"]].lower() == tokens[pos]
        for pos, span in zip(pay_pos, payload_spans, strict=True):
            assert dispatch_text[span["start"] : span["end"]].lower() == tokens[pos]
        assert len(expected_by_start) == len(highlights)

        dec = client.post(
            "/api/decode",
            json={"dispatch_text": dispatch_text, "passphrase": "compass-iron-lantern-bell"},
        )
        assert dec.status_code == 200
        assert dec.json()["plaintext"] == "Meet near the harbor clock at dusk — ☃"
        assert dec.json()["metadata"]["carrier_hex"] == "0xfe"

    def test_framed_carrier_highlight_spans_align_with_body_tokens(
        self,
        client: TestClient,
        fast_kdf: None,
    ) -> None:
        enc = client.post(
            "/api/encode",
            json={
                "plaintext": "Framed alignment check.",
                "passphrase": "ledger-iron-folio-key",
                "carrier_id": "correspondence",
            },
        )
        assert enc.status_code == 200
        body = enc.json()
        dispatch_text: str = body["dispatch_text"]
        assert body["telemetry"]["protocol_hex"] == "0x21"
        assert "--- BEGIN DISPATCH BODY ---" in dispatch_text

        tokens = tokenize(extract_dispatch_body(dispatch_text))
        pre_pos = body["slot_map"]["preamble_positions"]
        pay_pos = body["slot_map"]["payload_positions"]
        highlights = body["slot_map"]["highlight_spans"]

        preamble_spans = [s for s in highlights if s["kind"] == "preamble"]
        payload_spans = [s for s in highlights if s["kind"] == "payload"]
        for pos, span in zip(pre_pos, preamble_spans, strict=True):
            assert dispatch_text[span["start"] : span["end"]].lower() == tokens[pos]
        for pos, span in zip(pay_pos, payload_spans, strict=True):
            assert dispatch_text[span["start"] : span["end"]].lower() == tokens[pos]

    def test_compute_highlight_spans_direct_0x21_parity(self, fast_kdf: None) -> None:
        from sebald_carriers import encode_with_carrier
        from sebald_web.app import compute_highlight_spans

        for slug in ("neutral", "correspondence", "field-log"):
            res = encode_with_carrier(
                "Direct highlight check.",
                "ledger-ink-key",
                format_selector=slug,
            )
            assert res.version == 0x21
            spans = compute_highlight_spans(
                res.dispatch_text,
                res.preamble_positions,
                res.payload_positions,
            )
            tokens = tokenize(extract_dispatch_body(res.dispatch_text))
            pre_spans = [s for s in spans if s["kind"] == "preamble"]
            pay_spans = [s for s in spans if s["kind"] == "payload"]
            assert len(pre_spans) == len(res.preamble_positions)
            assert len(pay_spans) == len(res.payload_positions)
            for pos, sp in zip(res.preamble_positions, pre_spans, strict=True):
                assert res.dispatch_text[int(sp["start"]) : int(sp["end"])].lower() == tokens[pos]
            for pos, sp in zip(res.payload_positions, pay_spans, strict=True):
                assert res.dispatch_text[int(sp["start"]) : int(sp["end"])].lower() == tokens[pos]

    def test_empty_plaintext_and_bucket_override(self, client: TestClient, fast_kdf: None) -> None:
        enc = client.post(
            "/api/encode",
            json={
                "plaintext": "",
                "passphrase": "empty-note-archive-seal",
                "carrier_id": 0,
                "bucket_override": 128,
            },
        )
        assert enc.status_code == 200
        body = enc.json()
        assert body["telemetry"]["bucket_size"] == 128
        assert body["telemetry"]["bucket_name"] == "Extended"

        dec = client.post(
            "/api/decode",
            json={"dispatch_text": body["dispatch_text"], "passphrase": "empty-note-archive-seal"},
        )
        assert dec.status_code == 200
        assert dec.json()["plaintext"] == ""
        assert dec.json()["metadata"]["bucket_size"] == 128


class TestErrorsAndAntiOracle:
    def test_over_budget_rejected_ascii_and_multibyte(
        self, client: TestClient, fast_kdf: None
    ) -> None:
        for text in ("a" * 257, "é" * 129):
            resp = client.post(
                "/api/encode",
                json={"plaintext": text, "passphrase": "harbor-lantern-sentinel-bell", "carrier_id": "neutral"},
            )
            assert resp.status_code == 400
            data = resp.json()
            assert data["code"] == "BUDGET_EXCEEDED"
            assert "Traceback" not in resp.text

    def test_custom_cover_shortfall_and_missing_cover(
        self, client: TestClient, fast_kdf: None
    ) -> None:
        short = client.post(
            "/api/encode",
            json={
                "plaintext": "short test",
                "passphrase": "harbor-lantern-sentinel-bell",
                "carrier_id": "custom",
                "cover_text": "only five simple words here",
            },
        )
        assert short.status_code == 400
        assert short.json()["code"] == "BUDGET_EXCEEDED"
        assert "available_words=" in short.json()["error"]
        assert "required_words=" in short.json()["error"]

        missing = client.post(
            "/api/encode",
            json={"plaintext": "short test", "passphrase": "harbor-lantern-sentinel-bell", "carrier_id": "custom"},
        )
        assert missing.status_code == 400
        assert missing.json()["code"] == "CONFIGURATION_ERROR"

        unexpected = client.post(
            "/api/encode",
            json={
                "plaintext": "short test",
                "passphrase": "harbor-lantern-sentinel-bell",
                "carrier_id": "correspondence",
                "cover_text": "should not be accepted here",
            },
        )
        assert unexpected.status_code == 400
        assert unexpected.json()["code"] == "CONFIGURATION_ERROR"

    def test_empty_passphrase_encode_and_decode(self, client: TestClient, fast_kdf: None) -> None:
        enc = client.post(
            "/api/encode",
            json={"plaintext": "hi", "passphrase": "", "carrier_id": "neutral"},
        )
        assert enc.status_code == 400
        assert enc.json()["code"] == "CONFIGURATION_ERROR"

        dec = client.post(
            "/api/decode",
            json={"dispatch_text": "arbitrary prose", "passphrase": ""},
        )
        assert dec.status_code == 400
        assert dec.json() == {"error": VERIFICATION_FAILED_MESSAGE, "code": "VERIFICATION_FAILED"}

    def test_unified_verification_failure_without_oracle(
        self, client: TestClient, fast_kdf: None
    ) -> None:
        enc = client.post(
            "/api/encode",
            json={
                "plaintext": "secret-payload-sentinel",
                "passphrase": "harbor-lantern-sentinel-bell",
                "carrier_id": "correspondence",
            },
        )
        assert enc.status_code == 200
        dispatch = enc.json()["dispatch_text"]
        first_span = enc.json()["slot_map"]["highlight_spans"][0]
        tampered = (
            dispatch[: first_span["start"]]
            + "zzzzz"
            + dispatch[first_span["end"] :]
        )
        truncated = dispatch[: len(dispatch) // 3]
        bad_marker = dispatch.replace("--- BEGIN DISPATCH BODY ---", "--- BROKEN ---")

        expected = {"error": VERIFICATION_FAILED_MESSAGE, "code": "VERIFICATION_FAILED"}
        for bad_text, bad_pass in (
            (dispatch, "wrong-passphrase"),
            (tampered, "harbor-lantern-sentinel-bell"),
            (truncated, "harbor-lantern-sentinel-bell"),
            (bad_marker, "harbor-lantern-sentinel-bell"),
        ):
            resp = client.post(
                "/api/decode",
                json={"dispatch_text": bad_text, "passphrase": bad_pass},
            )
            assert resp.status_code == 400
            assert resp.json() == expected
            assert "Traceback" not in resp.text

    def test_validation_error_does_not_echo_secrets_or_log_them(
        self,
        client: TestClient,
        fast_kdf: None,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        sentinel_pass = "ULTRA_VESPER_LANTERN_9142"
        sentinel_plain = "ULTRA_SECRET_PLAINTEXT_8831"
        with caplog.at_level(logging.DEBUG):
            resp = client.post(
                "/api/encode",
                json={
                    "plaintext": sentinel_plain,
                    "passphrase": sentinel_pass,
                    "unexpected_field": True,
                },
            )
            assert resp.status_code == 422
            assert resp.json() == {"error": "Invalid request payload.", "code": "INVALID_REQUEST"}
            assert sentinel_pass not in resp.text
            assert sentinel_plain not in resp.text

            ok = client.post(
                "/api/encode",
                json={"plaintext": sentinel_plain, "passphrase": sentinel_pass},
            )
            assert ok.status_code == 200

        combined_logs = "\n".join(record.getMessage() for record in caplog.records)
        assert sentinel_pass not in combined_logs
        assert sentinel_plain not in combined_logs

    def test_weak_passphrase_rejected_override_and_decode_unaffected(
        self,
        client: TestClient,
        fast_kdf: None,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        weak_pw = "alpha beta gamma"
        with caplog.at_level(logging.DEBUG):
            rejected = client.post(
                "/api/encode",
                json={
                    "plaintext": "Weak guardrail check.",
                    "passphrase": weak_pw,
                    "carrier_id": "neutral",
                },
            )
            assert rejected.status_code == 400
            body = rejected.json()
            assert body["code"] == "WEAK_PASSPHRASE"
            assert weak_pw not in rejected.text

            # Over-budget takes precedence over weak passphrase
            over = client.post(
                "/api/encode",
                json={
                    "plaintext": "x" * 257,
                    "passphrase": weak_pw,
                    "carrier_id": "neutral",
                },
            )
            assert over.status_code == 400
            assert over.json()["code"] == "BUDGET_EXCEEDED"

            # Explicit override permits encoding
            ok = client.post(
                "/api/encode",
                json={
                    "plaintext": "Weak guardrail check.",
                    "passphrase": weak_pw,
                    "carrier_id": "neutral",
                    "allow_weak_passphrase": True,
                },
            )
            assert ok.status_code == 200
            dispatch = ok.json()["dispatch_text"]

            # Decode is never blocked by weak passphrase
            dec = client.post(
                "/api/decode",
                json={"dispatch_text": dispatch, "passphrase": weak_pw},
            )
            assert dec.status_code == 200
            assert dec.json()["plaintext"] == "Weak guardrail check."

        combined_logs = "\n".join(record.getMessage() for record in caplog.records)
        assert weak_pw not in combined_logs

    def test_rejects_bool_carrier_id(self, client: TestClient, fast_kdf: None) -> None:
        resp = client.post(
            "/api/encode",
            json={"plaintext": "hi", "passphrase": "harbor-lantern-sentinel-bell", "carrier_id": True},
        )
        assert resp.status_code == 422
        assert resp.json() == {"error": "Invalid request payload.", "code": "INVALID_REQUEST"}


class TestLoopbackAndStaticAssetAudit:
    @pytest.mark.parametrize("bad_host", ["0.0.0.0", "192.168.1.5", "localhost", "::"])
    def test_cli_refuses_non_loopback_host(
        self,
        monkeypatch: pytest.MonkeyPatch,
        bad_host: str,
    ) -> None:
        called = False

        def _fake_run(*_args: Any, **_kwargs: Any) -> None:
            nonlocal called
            called = True

        monkeypatch.setattr("uvicorn.run", _fake_run)
        assert main(["--host", bad_host]) == 2
        assert not called

    def test_cli_binds_strictly_to_loopback(self, monkeypatch: pytest.MonkeyPatch) -> None:
        captured: dict[str, Any] = {}

        def _fake_run(_app: Any, **kwargs: Any) -> None:
            captured.update(kwargs)

        monkeypatch.setattr("uvicorn.run", _fake_run)
        assert main(["--port", "8765"]) == 0
        assert captured["host"] == LOOPBACK_HOST == "127.0.0.1"
        assert captured["port"] == 8765
        assert captured["access_log"] is False

    def test_static_assets_have_no_external_urls_and_safe_storage(self) -> None:
        files = list(TEMPLATES_DIR.rglob("*")) + list(STATIC_DIR.rglob("*"))
        asset_files = [path for path in files if path.is_file()]
        assert asset_files

        for path in asset_files:
            text = path.read_text(encoding="utf-8")
            assert "http://" not in text, f"External http:// URL found in {path}"
            assert "https://" not in text, f"External https:// URL found in {path}"
            # Detect protocol-relative URLs (ignore JS single-line // comments at line start/after space).
            assert re.search(r"""(?:src|href|url\()\s*['"]?//""", text, re.IGNORECASE) is None, (
                f"Protocol-relative URL found in {path}"
            )
            assert "sessionStorage" not in text, f"sessionStorage found in {path}"

        index_html = (TEMPLATES_DIR / "index.html").read_text(encoding="utf-8")
        assert 'id="btn-copy-body"' in index_html
        assert 'id="passphrase-strength"' in index_html
        assert 'id="allow-weak-passphrase"' in index_html
        assert ">v1.2.0<" in index_html
        assert "0x20 positional weaving" in index_html
        password_inputs = re.findall(r"<input\b[^>]*type=\"password\"[^>]*>", index_html)
        assert len(password_inputs) == 2
        for tag in password_inputs:
            assert 'autocomplete="off"' in tag

        app_js = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        assert "Array.from(" in app_js
        assert "btn-copy-body" in app_js
        assert "--- BEGIN DISPATCH BODY ---" in app_js
        assert "--- END DISPATCH BODY ---" in app_js
        storage_calls = re.findall(r"localStorage\.\w+\(([^)]*)\)", app_js)
        assert storage_calls
        for args in storage_calls:
            assert "THEME_STORAGE_KEY" in args

        styles_css = (STATIC_DIR / "styles.css").read_text(encoding="utf-8")
        assert re.search(
            r"\[hidden\]\s*\{\s*display\s*:\s*none\s*!important\s*;\s*\}",
            styles_css,
        ) is not None


class TestLocalLauncherScript:
    LAUNCHER_PATH = Path(__file__).resolve().parent.parent / "scripts" / "run_local.sh"

    def test_launcher_exists_executable_and_valid_bash(self) -> None:
        assert self.LAUNCHER_PATH.is_file()
        assert os.access(self.LAUNCHER_PATH, os.X_OK)
        syntax = subprocess.run(
            ["bash", "-n", str(self.LAUNCHER_PATH)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert syntax.returncode == 0, syntax.stderr

    def test_launcher_help_and_loopback_validation(self) -> None:
        help_proc = subprocess.run(
            [str(self.LAUNCHER_PATH), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert help_proc.returncode == 0
        assert "127.0.0.1" in help_proc.stdout
        assert "--port" in help_proc.stdout

        bad_host = subprocess.run(
            [str(self.LAUNCHER_PATH), "--host", "0.0.0.0"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert bad_host.returncode == 2
        assert "127.0.0.1" in bad_host.stderr

        bad_port_flag = subprocess.run(
            [str(self.LAUNCHER_PATH), "--port", "99999"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert bad_port_flag.returncode == 2

        env = os.environ.copy()
        env["PORT"] = "abc"
        bad_port_env = subprocess.run(
            [str(self.LAUNCHER_PATH)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert bad_port_env.returncode == 2

    def test_launcher_has_no_external_urls(self) -> None:
        text = self.LAUNCHER_PATH.read_text(encoding="utf-8")
        assert "https://" not in text
        http_urls = re.findall(r"http://[^\s\"']+", text)
        for url in http_urls:
            assert url.startswith("http://127.0.0.1") or url.startswith("http://${LOOPBACK_HOST}"), (
                f"Unexpected non-loopback URL in launcher: {url}"
            )
