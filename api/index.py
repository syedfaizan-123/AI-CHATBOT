"""Vercel serverless entrypoint.

Vercel's Python runtime serves any WSGI app exported here as `app`.
The real Flask app lives one level up, so add the repo root to the path.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import app  # noqa: E402,F401
