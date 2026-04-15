"""
mcp_proxy.py — Stdio-to-HTTP JSON-RPC proxy for the Dataverse MCP endpoint.

Reads newline-delimited JSON-RPC requests from stdin, forwards each to
  POST {DATAVERSE_URL}/api/mcp
using a Bearer token, and writes the JSON-RPC response to stdout.

On a 401 the token is refreshed once via auth.py and the request is retried.

Environment variables (loaded from .env if present):
  DATAVERSE_URL     — required, e.g. https://orgXXXXXXXX.crm.dynamics.com
  TENANT_ID         — required for token refresh
  MCP_CLIENT_ID     — optional; triggers service-principal flow when set
  MCP_CLIENT_SECRET — required when MCP_CLIENT_ID is set
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from typing import Optional

import requests
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DATAVERSE_URL: str = os.environ["DATAVERSE_URL"].rstrip("/")
MCP_ENDPOINT: str = f"{DATAVERSE_URL}/api/mcp"
TENANT_ID: str = os.environ["TENANT_ID"]
CLIENT_ID: Optional[str] = os.environ.get("MCP_CLIENT_ID")
CLIENT_SECRET: Optional[str] = os.environ.get("MCP_CLIENT_SECRET")

_token: Optional[str] = None


# ---------------------------------------------------------------------------
# Token helpers
# ---------------------------------------------------------------------------

def _acquire_token() -> str:
    """Call auth.py as a subprocess and return the printed access token."""
    cmd = [
        sys.executable,
        os.path.join(os.path.dirname(__file__), "auth.py"),
        "--tenant-id", TENANT_ID,
        "--dataverse-url", DATAVERSE_URL,
    ]
    if CLIENT_ID:
        cmd += ["--client-id", CLIENT_ID]
    if CLIENT_SECRET:
        cmd += ["--client-secret", CLIENT_SECRET]

    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def _get_token() -> str:
    """Return the cached token, acquiring one if necessary."""
    global _token
    if _token is None:
        _token = _acquire_token()
    return _token


def _refresh_token() -> str:
    """Force a fresh token acquisition and update the cache."""
    global _token
    _token = _acquire_token()
    return _token


# ---------------------------------------------------------------------------
# Request forwarding
# ---------------------------------------------------------------------------

def _forward(payload: dict, token: str) -> requests.Response:
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    return requests.post(MCP_ENDPOINT, json=payload, headers=headers, timeout=30)


def handle_request(payload: dict) -> dict:
    """Forward a single JSON-RPC payload; retry once on 401."""
    token = _get_token()
    response = _forward(payload, token)

    if response.status_code == 401:
        # Token may have expired — refresh and retry exactly once.
        token = _refresh_token()
        response = _forward(payload, token)

    try:
        return response.json()
    except ValueError:
        # Return a JSON-RPC error if the response body is not valid JSON.
        return {
            "jsonrpc": "2.0",
            "id": payload.get("id"),
            "error": {
                "code": -32603,
                "message": "Invalid JSON received from Dataverse MCP endpoint",
                "data": response.text,
            },
        }


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main() -> None:
    for raw_line in sys.stdin:
        raw_line = raw_line.strip()
        if not raw_line:
            continue

        try:
            request_payload = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            error_response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32700,
                    "message": f"Parse error: {exc}",
                },
            }
            sys.stdout.write(json.dumps(error_response) + "\n")
            sys.stdout.flush()
            continue

        response_payload = handle_request(request_payload)
        sys.stdout.write(json.dumps(response_payload) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
