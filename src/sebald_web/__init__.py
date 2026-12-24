"""Sebald 2.0 loopback-only local web application (V.F.D.)."""

from sebald_web.app import (
    DEFAULT_PORT,
    LOOPBACK_HOST,
    app,
    compute_highlight_spans,
    create_app,
    main,
)

__all__ = [
    "DEFAULT_PORT",
    "LOOPBACK_HOST",
    "app",
    "compute_highlight_spans",
    "create_app",
    "main",
]
