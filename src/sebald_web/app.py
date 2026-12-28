"""Loopback-only FastAPI server and REST API for Sebald 2.0 (V.F.D.).

Security invariants:
- Binds strictly to ``127.0.0.1`` (refuses any other host with exit code 2).
- Disables CDN-backed OpenAPI/Swagger/ReDoc UI routes.
- Disables Uvicorn access logging and never logs passphrases, plaintexts, or dispatches.
- Overrides ``RequestValidationError`` and generic ``Exception`` handlers so raw
  request inputs and tracebacks are never echoed in HTTP responses.
- Runs Argon2id-backed encode/decode routes as sync ``def`` handlers so work
  executes off the async event loop.
"""

from __future__ import annotations

import argparse
import sys
import unicodedata
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, StrictInt

from sebald_carriers import (
    Carrier,
    encode_with_carrier,
    get_carrier,
    list_carriers,
    resolve_carrier,
)
from sebald_core import __version__
from sebald_core.crypto import MAX_PLAINTEXT_BYTES, validate_passphrase
from sebald_core.errors import (
    VERIFICATION_FAILED_MESSAGE,
    WEAK_PASSPHRASE_MESSAGE,
    BudgetError,
    ConfigError,
    SebaldVerificationError,
    WeakPassphraseError,
)
from sebald_core.passphrase import estimate_passphrase_strength
from sebald_core.stego import capacity_table, decode_dispatch
from sebald_core.tokenize import (
    _BODY_END_RE,
    _BODY_START_RE,
    _DASH_MAP,
    _INVISIBLE_CHARS,
    tokenize_with_spans,
)

LOOPBACK_HOST: str = "127.0.0.1"
DEFAULT_PORT: int = 8765

_TIER_NAME_BY_SIZE: dict[int, str] = {
    32: "Micro",
    64: "Standard",
    128: "Extended",
    256: "Maximum",
}

_PACKAGE_DIR: Path = Path(__file__).resolve().parent
TEMPLATES_DIR: Path = _PACKAGE_DIR / "templates"
STATIC_DIR: Path = _PACKAGE_DIR / "static"

_CSP_HEADER: str = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)


class EncodeRequest(BaseModel):
    """Request payload for ``POST /api/encode``."""

    model_config = ConfigDict(extra="forbid")

    plaintext: str
    passphrase: str
    carrier_id: StrictInt | str = "neutral"
    bucket_override: int | None = None
    cover_text: str | None = None
    allow_weak_passphrase: bool = False


class DecodeRequest(BaseModel):
    """Request payload for ``POST /api/decode``."""

    model_config = ConfigDict(extra="forbid")

    dispatch_text: str
    passphrase: str


def _locate_body_slice(dispatch_text: str) -> tuple[int, str]:
    """Return ``(body_start_offset, body_slice)`` inside ``dispatch_text``.

    Uses the exact boundary marker normalization probes from
    ``sebald_core.tokenize`` while preserving exact Unicode code-point offsets
    in the unmodified ``dispatch_text``.
    """
    lines = dispatch_text.splitlines(keepends=True)
    start_indices: list[int] = []
    end_indices: list[int] = []
    for idx, line in enumerate(lines):
        probe = (
            unicodedata.normalize("NFKC", line.rstrip("\r\n"))
            .translate(_INVISIBLE_CHARS)
            .translate(_DASH_MAP)
        )
        if _BODY_START_RE.match(probe):
            start_indices.append(idx)
        if _BODY_END_RE.match(probe):
            end_indices.append(idx)

    if len(start_indices) == 1 and len(end_indices) == 1 and end_indices[0] > start_indices[0]:
        body_start = sum(len(lines[i]) for i in range(start_indices[0] + 1))
        body_end = sum(len(lines[i]) for i in range(end_indices[0]))
        return body_start, dispatch_text[body_start:body_end]

    return 0, dispatch_text


def compute_highlight_spans(
    dispatch_text: str,
    preamble_positions: Sequence[int],
    payload_positions: Sequence[int],
) -> list[dict[str, int | str]]:
    """Compute exact Unicode code-point ``[start, end)`` spans inside ``dispatch_text``.

    For framed carriers (``0x01``–``0x05``), each body span is offset by the
    exact start index of the body inside ``dispatch_text``.
    """
    body_start, body_slice = _locate_body_slice(dispatch_text)
    token_spans = tokenize_with_spans(body_slice)

    highlights: list[dict[str, int | str]] = []
    for pos in preamble_positions:
        span = token_spans[pos]
        highlights.append(
            {
                "start": body_start + span.start,
                "end": body_start + span.end,
                "kind": "preamble",
            }
        )
    for pos in payload_positions:
        span = token_spans[pos]
        highlights.append(
            {
                "start": body_start + span.start,
                "end": body_start + span.end,
                "kind": "payload",
            }
        )

    highlights.sort(key=lambda item: int(item["start"]))
    return highlights


def _resolve_carrier_input(carrier_id: int | str) -> Carrier:
    """Resolve ``carrier_id`` from an int ID, hex string, or slug."""
    if isinstance(carrier_id, bool):
        raise ConfigError("Invalid carrier_id.")
    if isinstance(carrier_id, int):
        return get_carrier(carrier_id)
    if isinstance(carrier_id, str):
        return resolve_carrier(carrier_id)
    raise ConfigError("Invalid carrier_id.")


def _serialize_carrier(carrier: Carrier) -> dict[str, Any]:
    info = carrier.info
    return {
        "carrier_id": info.carrier_id,
        "carrier_hex": f"0x{info.carrier_id:02x}",
        "protocol_version": info.protocol_version,
        "protocol_hex": f"0x{info.protocol_version:02x}",
        "slug": info.slug,
        "name": info.name,
        "description": info.description,
        "aesthetic_tags": list(info.aesthetic_tags),
        "requires_cover_text": info.requires_cover_text,
    }


def create_app() -> FastAPI:
    """Create and configure the loopback-only Sebald 2.0 FastAPI application."""
    application = FastAPI(
        title="Sebald 2.0",
        version=__version__,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    application.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @application.middleware("http")
    async def security_headers_middleware(request: Request, call_next: Any) -> Response:
        response: Response = await call_next(request)
        response.headers["Content-Security-Policy"] = _CSP_HEADER
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.url.path in ("/api/encode", "/api/decode"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @application.exception_handler(RequestValidationError)
    async def sanitized_validation_handler(
        _request: Request, _exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"error": "Invalid request payload.", "code": "INVALID_REQUEST"},
        )

    @application.exception_handler(Exception)
    async def sanitized_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"error": "Internal dispatch error.", "code": "INTERNAL_ERROR"},
        )

    @application.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        html = (TEMPLATES_DIR / "index.html").read_text(encoding="utf-8")
        return HTMLResponse(content=html)

    @application.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @application.get("/api/formats")
    def formats() -> dict[str, list[dict[str, Any]]]:
        return {"formats": [_serialize_carrier(carrier) for carrier in list_carriers()]}

    @application.get("/api/capacity")
    def capacity() -> dict[str, list[dict[str, Any]]]:
        return {"tiers": [asdict(tier) for tier in capacity_table()]}

    @application.post("/api/encode")
    def encode_endpoint(payload: EncodeRequest) -> Response:
        try:
            carrier = _resolve_carrier_input(payload.carrier_id)
            if carrier.info.requires_cover_text:
                if payload.cover_text is None or payload.cover_text.strip() == "":
                    raise ConfigError("Custom cover mode (0xFE) requires cover text.")
                cover_text: str | None = payload.cover_text
            else:
                if payload.cover_text is not None and payload.cover_text != "":
                    raise ConfigError(
                        f"Format '{carrier.info.slug}' (0x{carrier.info.carrier_id:02x}) "
                        "does not accept cover text."
                    )
                cover_text = None

            validate_passphrase(payload.passphrase)
            plaintext_len = len(payload.plaintext.encode("utf-8"))
            if plaintext_len > MAX_PLAINTEXT_BYTES:
                raise BudgetError(
                    f"Plaintext length ({plaintext_len} bytes) exceeds maximum {MAX_PLAINTEXT_BYTES} UTF-8 bytes."
                )

            assessment = estimate_passphrase_strength(payload.passphrase)
            if assessment.is_weak and not payload.allow_weak_passphrase:
                raise WeakPassphraseError()

            result = encode_with_carrier(
                payload.plaintext,
                payload.passphrase,
                format_selector=carrier.info.slug,
                cover_text=cover_text,
                bucket_override=payload.bucket_override,
            )
        except WeakPassphraseError:
            return JSONResponse(
                status_code=400,
                content={"error": WEAK_PASSPHRASE_MESSAGE, "code": "WEAK_PASSPHRASE"},
            )
        except BudgetError as exc:
            return JSONResponse(
                status_code=400,
                content={"error": str(exc), "code": "BUDGET_EXCEEDED"},
            )
        except ConfigError as exc:
            return JSONResponse(
                status_code=400,
                content={"error": str(exc), "code": "CONFIGURATION_ERROR"},
            )

        highlights = compute_highlight_spans(
            result.dispatch_text,
            result.preamble_positions,
            result.payload_positions,
        )
        return JSONResponse(
            status_code=200,
            content={
                "dispatch_text": result.dispatch_text,
                "telemetry": {
                    "protocol_version": result.version,
                    "protocol_hex": f"0x{result.version:02x}",
                    "bucket_size": result.bucket_size,
                    "bucket_name": _TIER_NAME_BY_SIZE.get(result.bucket_size, "Unknown"),
                    "carrier_id": result.carrier_id,
                    "carrier_hex": f"0x{result.carrier_id:02x}",
                    "carrier_slug": carrier.info.slug,
                    "carrier_name": carrier.info.name,
                    "preamble_slot_count": len(result.preamble_positions),
                    "payload_slot_count": len(result.payload_positions),
                    "total_slots": len(result.preamble_positions) + len(result.payload_positions),
                    "total_tokens": result.total_tokens,
                },
                "slot_map": {
                    "preamble_positions": list(result.preamble_positions),
                    "payload_positions": list(result.payload_positions),
                    "highlight_spans": highlights,
                },
            },
        )

    @application.post("/api/decode")
    def decode_endpoint(payload: DecodeRequest) -> Response:
        try:
            decoded = decode_dispatch(payload.dispatch_text, payload.passphrase)
        except (SebaldVerificationError, ConfigError):
            return JSONResponse(
                status_code=400,
                content={
                    "error": VERIFICATION_FAILED_MESSAGE,
                    "code": "VERIFICATION_FAILED",
                },
            )

        cid = decoded.preamble.carrier_id
        carrier = get_carrier(cid)
        return JSONResponse(
            status_code=200,
            content={
                "plaintext": decoded.plaintext,
                "metadata": {
                    "protocol_version": decoded.preamble.version,
                    "protocol_hex": f"0x{decoded.preamble.version:02x}",
                    "carrier_id": cid,
                    "carrier_hex": f"0x{cid:02x}",
                    "carrier_slug": carrier.info.slug,
                    "carrier_name": carrier.info.name,
                    "bucket_size": decoded.bucket_size,
                    "bucket_name": _TIER_NAME_BY_SIZE.get(decoded.bucket_size, "Unknown"),
                },
            },
        )

    return application


app = create_app()


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sebald-web",
        description="Sebald 2.0 loopback-only Dispatch Desk web server (V.F.D.).",
    )
    parser.add_argument(
        "--host",
        default=LOOPBACK_HOST,
        help=f"Bind address (strictly restricted to {LOOPBACK_HOST}).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"TCP port on {LOOPBACK_HOST} (default: {DEFAULT_PORT}).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Start the loopback-only Uvicorn server on ``127.0.0.1``."""
    args = _build_parser().parse_args(argv)
    if args.host != LOOPBACK_HOST:
        print(
            f"V.F.D. // CONFIGURATION ERROR: Refusing to bind to non-loopback host {args.host!r}; "
            f"only {LOOPBACK_HOST} is permitted.",
            file=sys.stderr,
        )
        return 2
    if not (1 <= args.port <= 65535):
        print(
            f"V.F.D. // CONFIGURATION ERROR: Port must be between 1 and 65535 (got {args.port}).",
            file=sys.stderr,
        )
        return 2

    uvicorn.run(
        app,
        host=LOOPBACK_HOST,
        port=args.port,
        access_log=False,
        log_level="warning",
    )
    return 0
