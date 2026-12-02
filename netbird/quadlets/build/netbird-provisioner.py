#!/usr/bin/env python3
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import time

import requests


def check_response(response):
    try:
        response.raise_for_status()
    except requests.exceptions.HTTPError as error:
        raise requests.exceptions.HTTPError(
            f"{error}\nResponse body: {response.text}",
            response=response,
        ) from error


def response_list(response):
    check_response(response)
    data = response.json()
    if not isinstance(data, list) or any(
            not isinstance(item, dict) for item in data):
        raise RuntimeError(
            f"Unexpected response from {response.url}: "
            f"{response.status_code} {response.text}")
    return data


domain = os.getenv('DOMAIN')


nb_url = f"https://net.{domain}"
nb_api = f"{nb_url}/api"
auth_url = f"https://auth.{domain}"
idp_name = "authentik"
issuer = f"{auth_url}/application/o/netbird/"


netbird_oauth_client_secret = Path(
    "/run/secrets/netbird-oauth-client-secret").read_text(encoding="utf-8")
netbird_oauth_client_id = Path(
    "/run/secrets/netbird-oauth-client-id").read_text(encoding="utf-8")
netbird_bootstrap_pass = Path(
    "/run/secrets/netbird-bootstrap-pass").read_text(encoding="utf-8")

token_file = Path("/pat/token")
provisioner_token_name = "netbird-provisioner"
token = ""

start = time.monotonic()

while time.monotonic() - start < 30:
    try:
        response = requests.get(nb_api)
        if response.status_code in [404, 401] or response.status_code < 400:
            break

    except requests.exceptions.RequestException:
        pass
    print("waiting for api")
    time.sleep(5)

if not token_file.is_file() or not token_file.read_text().strip():
    setup_resp = requests.post(f"{nb_api}/setup", json={
        "email": f"nbadmin@{domain}",
        "name": "Netbird Admin",
        "password": netbird_bootstrap_pass,
        "create_pat": True,
        "pat_expire_in": 7
    })

    check_response(setup_resp)

    setup_json = setup_resp.json()
    token = setup_json.get("personal_access_token")
    if not token:
        raise RuntimeError(f"No PAT in setup response: {setup_json}")

    token_file.write_text(token)

else:
    token = token_file.read_text().strip()

headers = {
    "Accept": "application/json",
    "Authorization": f"Token {token}",
}

users_r = requests.get(f"{nb_api}/users", headers=headers)
users_j = response_list(users_r)
owner = next(
    (user for user in users_j if user.get("email") == f"nbadmin@{domain}"),
    None,
)
if owner is None:
    raise RuntimeError(f"Could not find NetBird owner nbadmin@{domain}")

tokens_url = f"{nb_api}/users/{owner['id']}/tokens"
tokens_r = requests.get(tokens_url, headers=headers)
tokens_j = response_list(tokens_r)
provisioner_tokens = [
    (
        item,
        datetime.fromisoformat(
            item["expiration_date"].replace("Z", "+00:00")
        ),
    )
    for item in tokens_j
    if item.get("name") == provisioner_token_name
]

renew_token = not provisioner_tokens
if provisioner_tokens:
    _, expiration = max(
        provisioner_tokens,
        key=lambda item: item[1],
    )
    renew_token = expiration <= datetime.now(timezone.utc) + timedelta(days=30)

if renew_token:
    token_r = requests.post(
        tokens_url,
        headers=headers,
        json={"name": provisioner_token_name, "expires_in": 365},
    )
    check_response(token_r)
    token_j = token_r.json()
    if not isinstance(token_j, dict):
        raise RuntimeError("Unexpected token creation response")
    new_token = token_j.get("plain_token")
    if not isinstance(new_token, str) or not new_token:
        raise RuntimeError(
            "Token creation response did not contain a plain token"
        )

    token_tmp = token_file.with_suffix(".tmp")
    token_tmp.write_text(new_token, encoding="utf-8")
    token_tmp.chmod(0o600)
    token_tmp.replace(token_file)
    token = new_token
    headers["Authorization"] = f"Token {token}"
    print("Created 365-day NetBird provisioner PAT")

print("Getting identity-providers")

idps_r = requests.get(f"{nb_api}/identity-providers", headers=headers)


idps_j = response_list(idps_r)

idp_id = next(
    (item["id"] for item in idps_j if item.get("name") == idp_name),
    None,
)

print("Getting accounts")
accounts_r = requests.get(f"{nb_api}/accounts", headers=headers)

accounts_j = response_list(accounts_r)
if not accounts_j or not {"id", "settings"}.issubset(accounts_j[0]):
    raise RuntimeError(
        f"Unexpected response from {accounts_r.url}: "
        f"{accounts_r.status_code} {accounts_r.text}")


account_id = accounts_j[0]["id"]


print("Getting account settings")
account_settings = accounts_j[0]["settings"]

if not account_settings.get("extra"):
    account_settings["extra"] = {}

account_settings["extra"]["user_approval_required"] = False
account_settings["jwt_groups_enabled"] = True
account_settings["jwt_groups_claim_name"] = "groups"
account_settings["dns_domain"] = f"n.{domain}"

print("Setting account settings")
settings_r = requests.put(f"{nb_api}/accounts/{account_id}",
                          headers=headers, json={"settings": account_settings})

print(settings_r.status_code, settings_r.text)
check_response(settings_r)

authentik_provider = {
    "type": "oidc",
    "name": idp_name,
    "issuer": issuer,
    "client_id": netbird_oauth_client_id,
    "client_secret": netbird_oauth_client_secret
}


if idp_id is not None:
    print("Updating identity-providers")
    provider_r = requests.put(
        f"{nb_api}/identity-providers/{idp_id}",
        headers=headers,
        json=authentik_provider,
    )
else:
    print("Creating identity-provider")
    provider_r = requests.post(
        f"{nb_api}/identity-providers",
        headers=headers,
        json=authentik_provider,
    )
check_response(provider_r)


for user in users_j:
    if user["role"] != "admin" and user["role"] != "owner":
        user_r = requests.put(
            f"{nb_api}/users/{user['id']}",
            headers=headers,
            json={
                "role": "admin",
                "auto_groups": [],
                "is_blocked": False
            }
        )
        check_response(user_r)
