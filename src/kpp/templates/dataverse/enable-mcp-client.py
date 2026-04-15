"""
enable-mcp-client.py — Allowlist an MCP client in a Dataverse environment.

Checks whether the given client ID already exists in the `allowedmcpclients`
table. If not found, creates a new entry with `isenabled` set to True.

Usage:
  python enable-mcp-client.py --client-id <APP_CLIENT_ID> \
      [--tenant-id <TENANT>] [--dataverse-url <URL>] \
      [--sp-client-id <SP_ID>] [--sp-client-secret <SP_SECRET>]

If --tenant-id and --dataverse-url are omitted the script reads
TENANT_ID and DATAVERSE_URL from the environment (or .env file).
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys

import requests
from dotenv import load_dotenv

load_dotenv()


# ---------------------------------------------------------------------------
# Token acquisition (delegates to auth.py)
# ---------------------------------------------------------------------------

def acquire_token(
    tenant_id: str,
    dataverse_url: str,
    sp_client_id: str | None = None,
    sp_client_secret: str | None = None,
) -> str:
    cmd = [
        sys.executable,
        os.path.join(os.path.dirname(__file__), "auth.py"),
        "--tenant-id", tenant_id,
        "--dataverse-url", dataverse_url,
    ]
    if sp_client_id:
        cmd += ["--client-id", sp_client_id]
    if sp_client_secret:
        cmd += ["--client-secret", sp_client_secret]

    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return result.stdout.strip()


# ---------------------------------------------------------------------------
# Dataverse Web API helpers
# ---------------------------------------------------------------------------

def _headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "Content-Type": "application/json",
        "OData-MaxVersion": "4.0",
        "OData-Version": "4.0",
    }


def _api(dataverse_url: str, path: str) -> str:
    return f"{dataverse_url.rstrip('/')}/api/data/v9.2/{path}"


def find_existing_client(
    dataverse_url: str, token: str, client_id: str
) -> dict | None:
    """Return the first allowedmcpclients record matching client_id, or None."""
    url = _api(
        dataverse_url,
        f"allowedmcpclients?$filter=clientid eq '{client_id}'&$select=allowedmcpclientid,clientid,isenabled",
    )
    response = requests.get(url, headers=_headers(token), timeout=30)
    response.raise_for_status()
    data = response.json()
    records = data.get("value", [])
    return records[0] if records else None


def create_mcp_client(
    dataverse_url: str, token: str, client_id: str
) -> dict:
    """Create a new allowedmcpclients record and return the created entity."""
    url = _api(dataverse_url, "allowedmcpclients")
    payload = {
        "clientid": client_id,
        "isenabled": True,
    }
    response = requests.post(url, json=payload, headers=_headers(token), timeout=30)
    response.raise_for_status()

    # 204 No Content is returned on create; retrieve the new record via OData-EntityId.
    entity_url = response.headers.get("OData-EntityId", "")
    if entity_url:
        get_resp = requests.get(entity_url, headers=_headers(token), timeout=30)
        get_resp.raise_for_status()
        return get_resp.json()

    return {"clientid": client_id, "isenabled": True}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Allowlist an MCP client in a Dataverse environment."
    )
    parser.add_argument(
        "--client-id",
        required=True,
        help="Application (client) ID to allowlist.",
    )
    parser.add_argument(
        "--tenant-id",
        default=os.environ.get("TENANT_ID"),
        help="Azure AD tenant ID. Falls back to TENANT_ID env var.",
    )
    parser.add_argument(
        "--dataverse-url",
        default=os.environ.get("DATAVERSE_URL"),
        help="Dataverse environment URL. Falls back to DATAVERSE_URL env var.",
    )
    parser.add_argument(
        "--sp-client-id",
        default=os.environ.get("MCP_CLIENT_ID"),
        help="Service-principal client ID for token acquisition (optional).",
    )
    parser.add_argument(
        "--sp-client-secret",
        default=os.environ.get("MCP_CLIENT_SECRET"),
        help="Service-principal client secret (required when --sp-client-id is set).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if not args.tenant_id:
        print("ERROR: --tenant-id or TENANT_ID env var is required.", file=sys.stderr)
        sys.exit(1)
    if not args.dataverse_url:
        print("ERROR: --dataverse-url or DATAVERSE_URL env var is required.", file=sys.stderr)
        sys.exit(1)

    print(f"Acquiring token for {args.dataverse_url} ...")
    token = acquire_token(
        tenant_id=args.tenant_id,
        dataverse_url=args.dataverse_url,
        sp_client_id=args.sp_client_id,
        sp_client_secret=args.sp_client_secret,
    )

    print(f"Checking allowedmcpclients for client ID: {args.client_id} ...")
    existing = find_existing_client(args.dataverse_url, token, args.client_id)

    if existing:
        status = "enabled" if existing.get("isenabled") else "disabled"
        print(
            f"Client already exists (id={existing['allowedmcpclientid']}, status={status}). "
            "No changes made."
        )
        return

    print("Client not found. Creating new allowedmcpclients entry ...")
    created = create_mcp_client(args.dataverse_url, token, args.client_id)
    print(f"Done. Created entry: {created}")


if __name__ == "__main__":
    main()
