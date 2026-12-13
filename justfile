set dotenv-load
set unstable

mod authentik
mod caddy
mod cockpit
mod common
mod forgejo
mod forgejo-runner
mod homarr
mod immich
mod jellyfin
mod netbird
mod open-webui
mod openproject
mod openspeedtest
mod secrets
mod syncthing
mod vaultwarden
mod discopanel

help:
    @just --list

[default]
all: secrets::install authentik::install caddy::install cockpit::install netbird::install openspeedtest::install forgejo::install open-webui::install openproject::install homarr::install vaultwarden::install forgejo-runner::install syncthing::install immich::install jellyfin::install discopanel::install common::post

regen-mods:
    for d in */; do [ -f "$d/justfile" ] && echo "mod ${d%/}"; done > mods.just

print-secrets:
    #!/usr/bin/env bash
    echo "Netbird bootstrap:"
    sudo podman secret inspect --showsecret --format "{{{{.SecretData}}}}" netbird-bootstrap-pass
    echo "Authentik bootstrap:"
    sudo podman secret inspect --showsecret --format "{{{{.SecretData}}}}" AUTHENTIK_BOOTSTRAP_PASSWORD
    echo "Openproject bootstrap:"
    sudo podman secret inspect --showsecret --format "{{{{.SecretData}}}}" openproject-bootstrap-pass

lint-just:
    find . -type f \( -iname 'justfile' -o -iname '.justfile' -o -iname '*.just' \) -print0 | xargs -0 -n1 just --fmt --check --justfile

fmt-just:
    find . -type f \( -iname 'justfile' -o -iname '.justfile' -o -iname '*.just' \) -print0 | xargs -0 -n1 just --fmt --justfile
