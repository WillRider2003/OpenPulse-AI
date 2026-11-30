"""Migra la dirección de una instalación OpenPulse existente desde macOS."""

import argparse
import ipaddress
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


PROJECT = "openpulse-lab"
PJSIP = Path("asterisk/conf/generado/pjsip.base.conf")
SIP_CERT = PJSIP.parent / "keys/asterisk.crt"
WEB_CA = Path("caddy/caddy_root_ca.crt")
PENDING = Path(".openpulse-cambio-ip.json")


def run(*command, stdin=None):
    result = subprocess.run(command, input=stdin, capture_output=True, text=True, check=False)
    if result.returncode:
        raise RuntimeError(f"Falló {' '.join(command[:2])} ({result.returncode}).")
    return result.stdout.strip()


def compose(*command, stdin=None):
    return run("docker", "compose", "-p", PROJECT, *command, stdin=stdin)


def occ(*command):
    return compose("exec", "-T", "-u", "www-data", "nextcloud", "php", "occ", *command)


def app_config(app, key, value):
    occ("config:app:set", app, key, "--value=" + value)


def write_private(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        file.write(content)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def check_project(config):
    if config.get("COMPOSE_PROJECT_NAME") != PROJECT:
        raise ValueError(f"La carpeta debe contener la instalación {PROJECT}.")
    for volume in ("kc_data", "nc_data", "asterisk_voicemail", "caddy_data"):
        run("docker", "volume", "inspect", f"{PROJECT}_{volume}")
    compose("config", "-q")


def prepare_files(env_text, config, previous, ip):
    replacements = {
        "HOST_IP": ip,
        "KC_HOSTNAME": f"https://{ip}:8444",
        "KC_REALM_URL": f"https://{ip}:8444/realms/openpulse",
    }
    if config.get("TURN_EXTERNAL_IP") == previous:
        replacements["TURN_EXTERNAL_IP"] = ip
    expected_pjsip = config.get("ASTERISK_PJSIP_FILE", str(PJSIP))
    if Path(expected_pjsip).resolve() != PJSIP.resolve():
        raise ValueError("La ruta de PJSIP no coincide con la de esta instalación.")
    if config.get("CADDY_FILE") != "./caddy/Caddyfile.openpulse":
        raise ValueError("La instalación no usa el Caddyfile parametrizado de OpenPulse.")

    for key, value in replacements.items():
        env_text, count = re.subn(rf"(?m)^{key}=.*$", f"{key}={value}", env_text)
        if count != 1:
            raise ValueError(f"Se esperaba una sola entrada {key} en .env.")
    addresses = re.compile(r"(?m)^(external_(?:media|signaling)_address\s*=\s*)([^\s]+)$")
    pjsip, count = addresses.subn(rf"\g<1>{ip}", PJSIP.read_text())
    if count != 4:
        raise ValueError("Se esperaban las cuatro direcciones de transporte de PJSIP.")
    pjsip = pjsip.replace("allow=ulaw,alaw,opus\n", "allow=ulaw,alaw,opus,vp8,h264\n", 1)
    return env_text, pjsip, replacements


def get_json(url, context, data=None, token=None, method=None):
    headers = {"Authorization": "Bearer " + token} if token else {}
    if isinstance(data, dict):
        headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    request = Request(url, data=data, headers=headers, method=method)
    with urlopen(request, timeout=8, context=context) as response:
        body = response.read()
    return json.loads(body) if body else None


def wait_http(url, context):
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        try:
            with urlopen(url, timeout=4, context=context) as response:
                return response.read()
        except (URLError, TimeoutError):
            time.sleep(2)
    raise RuntimeError(f"El servicio no respondió por HTTPS en {url}.")


def migrate_keycloak(config, previous, ip, context):
    base = f"https://{ip}:8444"
    token = get_json(base + "/realms/master/protocol/openid-connect/token", context, urlencode({
        "grant_type": "password", "client_id": "admin-cli",
        "username": config["KC_ADMIN"], "password": config["KC_ADMIN_PASSWORD"],
    }).encode())["access_token"]
    admin = base + "/admin/realms/openpulse"
    for name, port in (("portal", 8445), ("nextcloud", 8443)):
        clients = get_json(admin + "/clients?" + urlencode({"clientId": name}), context, token=token)
        client, = [client for client in clients if client["clientId"] == name]
        old, new = f"https://{previous}:{port}", f"https://{ip}:{port}"
        path = admin + "/clients/" + client["id"]
        attributes = client.get("attributes", {})
        logout = "post.logout.redirect.uris"
        current = attributes.get(logout, "")
        if current:
            attributes[logout] = current.replace(old, new)
        change = {"attributes": attributes}
        for key in ("redirectUris", "webOrigins"):
            change[key] = list(dict.fromkeys(value.replace(old, new) for value in client[key]))
        callback = "/auth/callback" if name == "portal" else "/apps/user_oidc/code"
        if new + callback not in change["redirectUris"]:
            raise ValueError(f"Falta la devolución OIDC esperada para {name}.")
        get_json(path, context, change, token, "PUT")
        if name == "portal":
            mappers = path + "/protocol-mappers/models"
            existing = get_json(mappers, context, token=token)
            if not any(mapper["name"] == "audiencia-nextcloud" for mapper in existing):
                get_json(mappers, context, {
                    "name": "audiencia-nextcloud",
                    "protocol": "openid-connect",
                    "protocolMapper": "oidc-audience-mapper",
                    "config": {"included.client.audience": "nextcloud", "access.token.claim": "true",
                               "id.token.claim": "false", "introspection.token.claim": "true"},
                }, token, "POST")


def migrate_nextcloud(previous, ip):
    domains = json.loads(occ("config:system:get", "trusted_domains", "--output=json"))
    for index, domain in enumerate(domains):
        if domain == previous and previous != ip:
            occ("config:system:set", "trusted_domains", str(index), "--value=" + ip)
    if ip not in domains and previous not in domains:
        occ("config:system:set", "trusted_domains", str(len(domains)), "--value=" + ip)
    nextcloud = f"https://{ip}:8443"
    portal = f"https://{ip}:8445"
    discovery = f"https://{ip}:8444/realms/openpulse/.well-known/openid-configuration"
    try:
        compose("exec", "-T", "nextcloud", "curl", "--fail", "--silent", "--max-time", "8",
                "--cacert", "/dev/stdin", discovery, stdin=WEB_CA.read_text())
    except RuntimeError as error:
        raise RuntimeError(f"Nextcloud no pudo verificar Keycloak en {discovery}. Revisa la conexión y repite el comando.") from error
    occ("config:system:set", "overwrite.cli.url", "--value=" + nextcloud)
    occ("user_oidc:provider", "Keycloak", "--discoveryuri=" + discovery, "--check-bearer=1")
    app_config("richdocuments", "public_wopi_url", f"https://{ip}:9443")
    occ("theming:config", "url", portal)
    sites = occ("config:app:get", "external", "sites")
    if sites:
        app_config("external", "sites", sites.replace(f"https://{previous}:8445", portal))
    old_turn, new_turn = f"{previous}:3478", f"{ip}:3478"
    for key in ("stun_servers", "turn_servers"):
        value = occ("config:app:get", "spreed", key)
        if old_turn in value:
            app_config("spreed", key, value.replace(old_turn, new_turn))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ip", type=ipaddress.IPv4Address)
    parser.add_argument("--check", action="store_true", help="Comprueba la instalación sin hacer cambios")
    args = parser.parse_args()
    if args.ip.is_loopback or args.ip.is_unspecified or args.ip.is_multicast or args.ip.is_link_local:
        raise ValueError("Usa la IPv4 de Tailscale o la IPv4 LAN de esta Mac.")
    ip = str(args.ip)
    env_file = Path(".env")
    env_text = env_file.read_text()
    config = dict(re.findall(r"(?m)^([A-Z0-9_]+)=(.*)$", env_text))
    previous = config["HOST_IP"]
    if PENDING.exists():
        migration = json.loads(PENDING.read_text())
        if migration["target"] != ip:
            raise ValueError("Hay una migración pendiente. Repite el comando con la dirección indicada en " + str(PENDING))
        previous = migration["previous"]
    env_text, pjsip, replacements = prepare_files(env_text, config, previous, ip)
    for key in (*replacements, "CADDY_FILE", "ASTERISK_PJSIP_FILE"):
        os.environ.pop(key, None)
    check_project(config)
    context = ssl.create_default_context(cafile=str(WEB_CA))
    extensions = run("openssl", "x509", "-in", str(SIP_CERT), "-noout", "-text")
    renew_sip = not re.search(rf"IP Address:{re.escape(ip)}(?=,|\s|$)", extensions)
    print(f"Proyecto {PROJECT}: {previous} → {ip}.", flush=True)
    if args.check:
        print("Se validaron la configuración Compose, los volúmenes, PJSIP y los certificados existentes.")
        return

    addresses = run("/sbin/ifconfig")
    if not re.search(rf"(?m)^\s*inet {re.escape(ip)}\s", addresses):
        raise ValueError("La IP no aparece en esta Mac. Comprueba que la VPN o el Wi-Fi estén conectados.")
    if not PENDING.exists():
        backup = Path(".openpulse-respaldo-ip-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        backup.mkdir(mode=0o700)
        for file in (env_file, PJSIP, SIP_CERT):
            shutil.copy2(file, backup / file.name)
        write_private(PENDING, json.dumps({"previous": previous, "target": ip}).encode())
        print(f"Respaldo privado: {backup}", flush=True)

    if renew_sip:
        with tempfile.TemporaryDirectory() as directory:
            certificate = Path(directory) / "asterisk.crt"
            san_addresses = ",".join(f"IP:{address}" for address in dict.fromkeys((previous, ip)))
            run("openssl", "req", "-new", "-x509", "-key", str(SIP_CERT.with_suffix(".key")),
                "-out", str(certificate), "-days", "365", "-subj", "/CN=openpulse.local",
                "-addext", "subjectAltName=DNS:openpulse.local," + san_addresses)
            write_private(SIP_CERT, certificate.read_bytes())
    write_private(env_file, env_text.encode())
    write_private(PJSIP, pjsip.encode())
    compose("config", "-q")
    print("Arrancando los servicios del proyecto existente…", flush=True)
    compose("up", "-d")
    if renew_sip:
        compose("restart", "asterisk")
    discovery = f"https://{ip}:8444/realms/openpulse/.well-known/openid-configuration"
    issuer = json.loads(wait_http(discovery, context))["issuer"]
    if issuer != f"https://{ip}:8444/realms/openpulse":
        raise RuntimeError("El emisor de Keycloak sigue usando otra dirección.")
    migrate_keycloak(config, previous, ip, context)
    migrate_nextcloud(previous, ip)
    wait_http(f"https://{ip}:8443/status.php", context)
    wait_http(f"https://{ip}:9443/hosting/discovery", context)
    wait_http(f"https://{ip}:8445/login", context)
    PENDING.unlink()
    print(f"Portal: https://{ip}:8445/ | Nextcloud: https://{ip}:8443/", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError, KeyError) as error:
        sys.exit(f"Error: {error}")
