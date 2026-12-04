"""Provisiona administración del portal en una instalación existente de OpenPulse."""

import argparse
import getpass
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CLIENTE = "portal-gestion"


def provisionar(proyecto, entrada, compartir=False):
    base = ["docker", "compose", "-p", proyecto]
    if compartir:
        base += ["--env-file", ".env.compartir", "-f", "docker-compose.yml", "-f", "compose.compartir.yml"]
    base += ["exec", "-T", "keycloak"]
    archivo_admin = ".env.admin.compartir" if compartir else ".env.admin"
    temporal = "/tmp/openpulse-admin-" + secrets.token_hex(12)
    config = temporal + "/kcadm.config"

    def ejecutar(args, datos=None):
        entrada_docker = {"input": json.dumps(datos)} if datos is not None else {"stdin": subprocess.DEVNULL}
        resultado = subprocess.run(base + args, cwd=RAIZ, capture_output=True, text=True, timeout=40,
                                   **entrada_docker)
        if resultado.returncode:
            if args[0].endswith("kcadm.sh"):
                raise RuntimeError(f"No se completó la operación de Keycloak «{args[1]} {args[2]}».")
            raise RuntimeError("No se pudo autenticar el administrador de Docker/Keycloak.")
        return resultado.stdout

    def kc(accion, recurso, *args, datos=None, realm=True):
        destino = ("-r", "openpulse") if realm else ()
        cuerpo = ("-f", "-") if datos is not None else ()
        return ejecutar(["/opt/keycloak/bin/kcadm.sh", accion, recurso, *destino,
                         "--config", config, *args, *cuerpo], datos)

    def buscar(recurso, filtro):
        return json.loads(kc("get", recurso, "-q", filtro))

    try:
        ejecutar(["sh", "-ec", 'umask 077; mkdir "$1"; exec /opt/keycloak/bin/kcadm.sh config credentials --config "$2" --server http://localhost:8080 --realm master --user "$KC_BOOTSTRAP_ADMIN_USERNAME" --password "$KC_BOOTSTRAP_ADMIN_PASSWORD"', "sh", temporal, config])
        candidatos = buscar("users", "username=admin")
        usuarios = [item for item in candidatos if item["username"] == "admin"]
        if usuarios:
            usuario = json.loads(kc("get", f"users/{usuarios[0]['id']}"))
            archivo = RAIZ / archivo_admin
            vinculado = archivo.exists() and f"OPENPULSE_ADMIN_SUB={usuario['id']}" in archivo.read_text().splitlines()
            pendiente = (usuario.get("firstName") == "Administración" and usuario.get("lastName") == "OpenPulse"
                         and {"UPDATE_PASSWORD", "CONFIGURE_TOTP"} <= set(usuario.get("requiredActions", [])))
            if not usuario.get("enabled") or not (vinculado or pendiente):
                raise RuntimeError("Ya existe otra cuenta admin en el realm openpulse.")
        else:
            clave = sys.stdin.readline().rstrip("\r\n") if entrada else getpass.getpass("Contraseña inicial del administrador: ")
            if len(clave) < 12:
                raise ValueError("La contraseña inicial debe tener al menos 12 caracteres.")
            kc("create", "users", datos={
                "username": "admin", "enabled": True, "firstName": "Administración", "lastName": "OpenPulse",
                "requiredActions": ["UPDATE_PASSWORD", "CONFIGURE_TOTP"],
                "credentials": [{"type": "password", "value": clave, "temporary": True}],
            })
            usuario = next(item for item in buscar("users", "username=admin") if item["username"] == "admin")

        clientes = buscar("clients", f"clientId={CLIENTE}")
        if not clientes:
            kc("create", "clients", datos={
                "clientId": CLIENTE, "name": "Gestión del portal OpenPulse", "enabled": True,
                "protocol": "openid-connect", "publicClient": False, "clientAuthenticatorType": "client-secret",
                "serviceAccountsEnabled": True, "standardFlowEnabled": False,
                "implicitFlowEnabled": False, "directAccessGrantsEnabled": False,
            })
            clientes = buscar("clients", f"clientId={CLIENTE}")
        cliente = clientes[0]
        if not cliente["serviceAccountsEnabled"] or cliente["standardFlowEnabled"] or cliente["publicClient"]:
            raise RuntimeError("El cliente administrativo tiene una configuración inesperada.")
        ejecutar(["/opt/keycloak/bin/kcadm.sh", "add-roles", "-r", "openpulse", "--config", config,
                  "--uusername", f"service-account-{CLIENTE}", "--cclientid", "realm-management",
                  "--rolename", "view-users", "--rolename", "manage-users", "--rolename", "view-events"])
        realm = json.loads(kc("get", "realms/openpulse", realm=False))
        tipos = realm.get("enabledEventTypes") or []
        ajustes = {"eventsEnabled": True, "eventsExpiration": 30 * 86400, "bruteForceProtected": True,
                   "failureFactor": 5, "maxFailureWaitSeconds": 900}
        if tipos and "LOGIN_ERROR" not in tipos:
            ajustes["enabledEventTypes"] = [*tipos, "LOGIN_ERROR"]
        kc("update", "realms/openpulse", datos=ajustes, realm=False)
        secreto = json.loads(kc("get", f"clients/{cliente['id']}/client-secret"))["value"]
        with tempfile.NamedTemporaryFile(dir=RAIZ, prefix=".admin-", delete=False, mode="w", encoding="utf-8") as archivo:
            ruta = Path(archivo.name)
            archivo.write(f"OPENPULSE_ADMIN_SUB={usuario['id']}\nOPENPULSE_ADMIN_CLIENT_SECRET={secreto}\n")
        try:
            os.replace(ruta, RAIZ / archivo_admin)
        finally:
            ruta.unlink(missing_ok=True)
        print("Cuenta administradora y cliente privado configurados.")
    finally:
        subprocess.run(base + ["sh", "-c", 'rm -f "$1/kcadm.config"; rmdir "$1" 2>/dev/null || :', "sh", temporal],
                       cwd=RAIZ, stdin=subprocess.DEVNULL, capture_output=True, timeout=15)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--password-stdin", action="store_true")
    parser.add_argument("--compartir", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", args.project):
        parser.error("Proyecto Compose inválido.")
    try:
        provisionar(args.project, args.password_stdin, args.compartir)
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        print("No se completó el alta administrativa:", exc, file=sys.stderr)
        sys.exit(1)
