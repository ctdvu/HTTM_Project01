"""Vercel Python Serverless Function entrypoint for GlucoSense AI v2.3."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_demo import DemoRequestHandler


class handler(DemoRequestHandler):
    """Vercel BaseHTTPRequestHandler entrypoint serving Web UI + all 28 REST API endpoints."""

    pass
