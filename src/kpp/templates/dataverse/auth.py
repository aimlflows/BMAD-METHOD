"""
auth.py — Azure Identity token acquisition for Dataverse.

Usage:
  # Device code (interactive)
  python auth.py --tenant-id <TENANT> --dataverse-url <URL>

  # Service principal
  python auth.py --tenant-id <TENANT> --dataverse-url <URL> \
                 --client-id <ID> --client-secret <SECRET>

Prints the access token to stdout so it can be consumed by other scripts.
"""

from __future__ import annotations

import argparse
import sys

from azure.identity import (
    ClientSecretCredential,
    DeviceCodeCredential,
    TokenCachePersistenceOptions,
)


def build_scope(dataverse_url: str) -> str:
    """Return the OAuth2 scope string for a Dataverse environment."""
    url = dataverse_url.rstrip("/")
    return f"{url}/.default"


def acquire_token_device_code(tenant_id: str, dataverse_url: str) -> str:
    """Interactive device-code flow with a persistent token cache."""
    cache_options = TokenCachePersistenceOptions(name="kyros-kpp-cache")
    credential = DeviceCodeCredential(
        tenant_id=tenant_id,
        cache_persistence_options=cache_options,
    )
    scope = build_scope(dataverse_url)
    token = credential.get_token(scope)
    return token.token


def acquire_token_service_principal(
    tenant_id: str,
    dataverse_url: str,
    client_id: str,
    client_secret: str,
) -> str:
    """Non-interactive service principal (client credentials) flow."""
    credential = ClientSecretCredential(
        tenant_id=tenant_id,
        client_id=client_id,
        client_secret=client_secret,
    )
    scope = build_scope(dataverse_url)
    token = credential.get_token(scope)
    return token.token


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Acquire an Azure access token for a Dataverse environment."
    )
    parser.add_argument(
        "--tenant-id",
        required=True,
        help="Azure AD tenant ID (GUID).",
    )
    parser.add_argument(
        "--dataverse-url",
        required=True,
        help="Dataverse environment URL, e.g. https://orgXXXXXXXX.crm.dynamics.com",
    )
    parser.add_argument(
        "--client-id",
        default=None,
        help="Service principal application (client) ID. Omit to use device code flow.",
    )
    parser.add_argument(
        "--client-secret",
        default=None,
        help="Service principal client secret. Required when --client-id is provided.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    use_service_principal = args.client_id is not None

    if use_service_principal:
        if not args.client_secret:
            print(
                "ERROR: --client-secret is required when --client-id is provided.",
                file=sys.stderr,
            )
            sys.exit(1)
        token = acquire_token_service_principal(
            tenant_id=args.tenant_id,
            dataverse_url=args.dataverse_url,
            client_id=args.client_id,
            client_secret=args.client_secret,
        )
    else:
        token = acquire_token_device_code(
            tenant_id=args.tenant_id,
            dataverse_url=args.dataverse_url,
        )

    # Print token to stdout for consumption by other scripts / shell pipelines.
    print(token)


if __name__ == "__main__":
    main()
