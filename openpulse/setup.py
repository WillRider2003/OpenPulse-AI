"""Aprovisionamiento de OpenPulse desde macOS, Linux o Windows."""
import argparse
import base64
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time

RAIZ = Path(__file__).resolve().parent
ENV = RAIZ / ".env"
ENV_COMPARTIR = RAIZ / ".env.compartir"
EQUIPO = (
    ("1001", "willian.antaurco", "Willian", "Antaurco"),
    ("1002", "rosell.pretel", "Rosell", "Pretel"),
    ("1003", "abdon.vallejo", "Abdon", "Vallejo"),
    ("1004", "lucia.gil", "Lucia", "Gil"),
    ("1005", "luis.paredes", "Luis", "Paredes"),
)


def escribir_nuevo(path, contenido):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as archivo:
        archivo.write(contenido)


def inicializar(ip, proyecto, *, compartir=False, dominio=None, tls_dir=None):
    host = ipaddress.IPv4Address(ip)
    if host.is_loopback or host.is_unspecified or host.is_multicast or host.is_link_local:
        raise ValueError("Indica la IPv4 LAN del equipo servidor")
    host = str(host)
    config = {
        "HOST_IP": host, "COMPOSE_PROJECT_NAME": proyecto,
        "OPENPULSE_BOOTSTRAP_ID": secrets.token_hex(24),
        "DB_PASSWORD": secrets.token_urlsafe(24),
        "NC_ADMIN_USER": "admin", "NC_ADMIN_PASSWORD": secrets.token_urlsafe(24),
        "COLLABORA_ADMIN": "admin", "COLLABORA_PASSWORD": secrets.token_urlsafe(24),
        "KC_ADMIN": "admin", "KC_ADMIN_PASSWORD": secrets.token_urlsafe(24),
        "USERS_PASSWORD": secrets.token_urlsafe(18),
        "NC_BOT_PASSWORD": secrets.token_urlsafe(24),
        "LDAP_ADMIN_PASSWORD": secrets.token_urlsafe(24),
        "GRAFANA_ADMIN_PASSWORD": secrets.token_urlsafe(24),
        "TURN_SECRET": secrets.token_urlsafe(24), "PORTAL_SECRET": secrets.token_urlsafe(48),
        "KC_HOSTNAME": f"https://{host}:8444",
        "KC_REALM_URL": f"https://{host}:8444/realms/openpulse",
        "KC_BACKCHANNEL_URL": "http://keycloak:8080/realms/openpulse",
        "PORTAL_SECURE_COOKIE": "true",
        "OPENPULSE_NC_UID_MODE": "oidc",
        "NC_SSO_PROVIDER_ID": "1",
        "ASTERISK_PJSIP_FILE": "./asterisk/conf/generado/pjsip.base.conf",
        "CADDY_FILE": "./caddy/Caddyfile.openpulse",
        "OLLAMA_MODEL": "qwen2.5:1.5b",
    }
    if compartir:
        if ipaddress.IPv4Address(host) not in ipaddress.IPv4Network("100.64.0.0/10") or not dominio or not re.fullmatch(
                r"[a-z0-9][a-z0-9.-]*\.ts\.net", dominio) or not tls_dir:
            raise ValueError("Indica la IPv4, el DNS de Tailscale y el directorio de su certificado HTTPS.")
        tls = Path(tls_dir).expanduser().resolve()
        if not all((tls / nombre).is_file() for nombre in ("cert.pem", "key.pem")):
            raise ValueError("El directorio TLS debe contener cert.pem y key.pem.")
        config.update({
            "OPENPULSE_TS_IP": host, "OPENPULSE_TS_HOST": dominio, "OPENPULSE_TLS_DIR": f"'{tls}'",
            "OPENPULSE_KC_DB_PASSWORD": secrets.token_urlsafe(32),
            "KC_HOSTNAME": f"https://{dominio}:8444",
            "KC_REALM_URL": f"https://{dominio}:8444/realms/openpulse",
            "ASTERISK_PJSIP_FILE": "./asterisk/conf/generado-compartir/pjsip.base.conf",
        })
    archivo = ENV_COMPARTIR if compartir else ENV
    escribir_nuevo(archivo, "".join(f"{clave}={valor}\n" for clave, valor in config.items()))
    print(f"Configuración creada en {archivo.name}. Guarda una copia privada.", flush=True)


def leer_env(archivo=ENV):
    if not archivo.is_file():
        raise ValueError(f"Falta {archivo.name}. Usa init-config en una instalación nueva.")
    datos = {}
    for linea in archivo.read_text(encoding="utf-8-sig").splitlines():
        match = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", linea)
        if match:
            datos[match[1]] = match[2].strip().strip("'\"")
    return datos


def comando(*args, entrada=None, silencioso=False, opcional=False):
    proceso = subprocess.run(args, cwd=RAIZ, input=entrada, text=True, encoding="utf-8",
                             errors="replace", capture_output=silencioso or opcional)
    if proceso.returncode and not opcional:
        # Los comandos de administración incluyen credenciales. Imprimir solo la operación.
        raise RuntimeError(f"Falló una operación de {'Docker' if args[0] == 'docker' else args[0]}.")
    return proceso


class Instalacion:
    def __init__(self, config, proyecto, compartir=False):
        self.config = config
        self.ip = config["HOST_IP"]
        self.proyecto = proyecto
        self.compartir = compartir
        self.dominio = config["OPENPULSE_TS_HOST"] if compartir else self.ip
        self.dc = ("docker", "compose", "--project-name", proyecto, "--env-file",
                   str(ENV_COMPARTIR if compartir else ENV))
        if compartir:
            self.dc += ("-f", "docker-compose.yml", "-f", "compose.compartir.yml")
        self.nextcloud = f"https://{self.dominio}:8443"
        self.portal = f"https://{self.dominio}:8445"

    def compose(self, *args, **opciones):
        return comando(*self.dc, *args, **opciones)

    def occ(self, *args, **opciones):
        return self.compose("exec", "-T", "-u", "www-data", "nextcloud",
                            "php", "occ", *args, silencioso=True, **opciones)

    def kc(self, *args, datos=None, **opciones):
        entrada = json.dumps(datos, ensure_ascii=True) if datos is not None else None
        return self.compose("exec", "-T", "keycloak", "/opt/keycloak/bin/kcadm.sh",
                            *args, silencioso=True, entrada=entrada, **opciones)

    def esperar(self, verificar, servicio, limite=360):
        print(f"Esperando {servicio}…", flush=True)
        fin = time.monotonic() + limite
        while time.monotonic() < fin:
            if verificar():
                return
            time.sleep(3)
        raise RuntimeError(f"{servicio} no estuvo listo. Consulta docker compose logs {servicio}.")

    def verificar_bootstrap(self):
        identificador = self.config.get("OPENPULSE_BOOTSTRAP_ID")
        if not identificador or not re.fullmatch(r"[0-9a-f]{48}", identificador):
            raise ValueError("bootstrap requiere un .env creado con init-config")
        marca = RAIZ / f".openpulse-bootstrap-{self.proyecto}"
        volumenes = comando("docker", "volume", "ls", "-q", "--filter",
                            f"label=com.docker.compose.project={self.proyecto}", silencioso=True).stdout
        if volumenes.strip() and (not marca.exists() or marca.read_text().strip() != identificador):
            raise RuntimeError("El proyecto ya tiene volúmenes. Usa update-portal desde la instalación existente.")
        if not marca.exists():
            escribir_nuevo(marca, identificador + "\n")
        elif marca.read_text().strip() != identificador:
            raise RuntimeError("La identidad de la instalación y el archivo .env no coinciden.")

    def telefonia(self):
        destino = RAIZ / "asterisk" / "conf" / ("generado-compartir" if self.compartir else "generado")
        destino.mkdir(parents=True, exist_ok=True)
        base = destino / "pjsip.base.conf"
        extensiones = {ext for ext, *_ in EQUIPO}
        ruta_config = os.environ.get("ASTERISK_PJSIP_FILE") or self.config.get("ASTERISK_PJSIP_FILE")
        if ruta_config and (RAIZ / ruta_config).resolve() != base.resolve():
            raise ValueError("ASTERISK_PJSIP_FILE debe apuntar a asterisk/conf/generado/pjsip.base.conf. "
                             "Consulta la migración de Telefonía IP para conservar la configuración privada.")
        if not base.exists():
            if (destino / "credenciales-sip.txt").exists():
                raise RuntimeError("Falta pjsip.base.conf. Restaura la copia privada antes de regenerar.")
            texto = (destino.parent / "pjsip.conf.template").read_text(encoding="utf-8")
            texto = texto.replace("@HOST_IP@", str(ipaddress.IPv4Address(self.ip)))
            for ext in sorted(extensiones):
                marcador = f"@SIP_{ext}@"
                if texto.count(marcador) != 1:
                    raise ValueError(f"Marcador SIP inválido para {ext}")
                texto = texto.replace(marcador, secrets.token_urlsafe(24))
            escribir_nuevo(base, texto)
        credenciales = dict(re.findall(
            r"(?m)^username=(100[1-5])\s*\npassword=([^\r\n]+)$", base.read_text(encoding="utf-8")))
        if credenciales.keys() != extensiones:
            raise ValueError("pjsip.base.conf debe contener las cinco credenciales SIP generadas.")
        ficha = destino / "credenciales-sip.txt"
        if not ficha.exists():
            escribir_nuevo(ficha, "".join(f"{ext}={credenciales[ext]}\n" for ext in sorted(extensiones)))

        (destino / "keys").mkdir(mode=0o700, exist_ok=True)
        buzones = extensiones | {"610"}
        config_buzon = destino / "voicemail.conf"
        ficha_buzon = destino / "credenciales-buzon.txt"
        if not config_buzon.exists():
            if ficha_buzon.exists():
                raise RuntimeError("Falta voicemail.conf. Restaura la copia privada.")
            pines = {ext: str(10000000 + secrets.randbelow(90000000)) for ext in sorted(buzones)}
            nombres = {ext: f"{nombre} {apellido}" for ext, _, nombre, apellido in EQUIPO}
            nombres["610"] = "Grupo de llamadas"
            texto = "[general]\nformat=wav\nmaxmsg=50\nmaxsecs=180\nminsecs=2\n\n[openpulse]\n"
            texto += "".join(f"{ext} => {pines[ext]},{nombres[ext]}\n" for ext in pines)
            escribir_nuevo(config_buzon, texto)
        if not ficha_buzon.exists():
            pines = dict(re.findall(r"(?m)^(\d+) => (\d+),", config_buzon.read_text(encoding="utf-8")))
            if pines.keys() != buzones:
                raise ValueError("voicemail.conf no contiene todos los buzones esperados.")
            escribir_nuevo(ficha_buzon, "".join(f"{ext}={pines[ext]}\n" for ext in sorted(pines)))
        web = destino / "pjsip_webrtc.conf"
        if not web.exists():
            bloques = []
            for ext, _, nombre, apellido in EQUIPO:
                firma = hmac.digest(self.config["TURN_SECRET"].encode(), f"sip-web:{ext}".encode(), hashlib.sha256)
                clave = re.sub(r"[+/=]", "x", base64.b64encode(firma).decode()[:24])
                bloques.append(f"""[w{ext}]
type=endpoint
context=internos
disallow=all
allow=ulaw
webrtc=yes
dtls_auto_generate_cert=yes
direct_media=no
rtp_symmetric=yes
force_rport=yes
rewrite_contact=yes
tos_audio=ef
cos_audio=5
auth=w{ext}
aors=w{ext}
callerid="{nombre} {apellido} (portal)" <{ext}>
[w{ext}]
type=auth
auth_type=userpass
username=w{ext}
password={clave}
[w{ext}]
type=aor
max_contacts=1
remove_existing=yes
""")
            # Extension senuelo SOLO para la auditoria de hacking etico (scripts/5_seguridad_hacking_etico_real.ps1):
            # clave debil a proposito y contexto bloqueado [default], asi que aunque se comprometa no puede llamar.
            if not self.compartir:
                bloques.append("""[9999]
type=endpoint
context=default
disallow=all
allow=ulaw
auth=9999
aors=9999
callerid="Auditoria (senuelo)" <9999>
[9999]
type=auth
auth_type=userpass
username=9999
password=Clave9999!
[9999]
type=aor
max_contacts=1
remove_existing=yes
""")
            escribir_nuevo(web, "\n".join(bloques))

    def identidad(self):
        def entrar():
            return self.kc("config", "credentials", "--server", "http://localhost:8080",
                           "--realm", "master", "--user", self.config["KC_ADMIN"],
                           "--password", self.config["KC_ADMIN_PASSWORD"], opcional=True).returncode == 0
        self.esperar(entrar, "keycloak")
        if self.kc("get", "realms/openpulse", opcional=True).returncode:
            self.kc("create", "realms", "-f", "-", datos={
                "realm": "openpulse", "enabled": True, "displayName": "OpenPulse AI",
                "loginTheme": "openpulse", "sslRequired": "external",
                "internationalizationEnabled": True, "supportedLocales": ["es", "en"], "defaultLocale": "es",
            })
        for nombre, url, callback, publico in (
            ("portal", self.portal, "/auth/callback", True),
            ("nextcloud", self.nextcloud, "/apps/user_oidc/code", False),
        ):
            encontrada = json.loads(self.kc("get", "clients", "-r", "openpulse", "-q", f"clientId={nombre}").stdout)
            if not encontrada:
                cliente = {"clientId": nombre, "protocol": "openid-connect", "enabled": True,
                           "publicClient": publico, "standardFlowEnabled": True,
                           "directAccessGrantsEnabled": False,
                           "redirectUris": [url + callback] if publico else [url + callback, url + "/index.php" + callback],
                           "webOrigins": [url], "attributes": {"post.logout.redirect.uris": url + "/"}}
                if publico:
                    cliente["attributes"]["pkce.code.challenge.method"] = "S256"
                self.kc("create", "clients", "-r", "openpulse", "-f", "-", datos=cliente)
        # El token del portal también debe ser válido para Nextcloud (chat de Talk como la propia persona)
        cliente_portal = json.loads(self.kc("get", "clients", "-r", "openpulse", "-q", "clientId=portal").stdout)[0]
        mapeos = json.loads(self.kc("get", f"clients/{cliente_portal['id']}/protocol-mappers/models", "-r", "openpulse").stdout)
        if not any(m.get("name") == "audiencia-nextcloud" for m in mapeos):
            self.kc("create", f"clients/{cliente_portal['id']}/protocol-mappers/models", "-r", "openpulse", "-f", "-", datos={
                "name": "audiencia-nextcloud", "protocol": "openid-connect", "protocolMapper": "oidc-audience-mapper",
                "config": {"included.client.audience": "nextcloud", "access.token.claim": "true",
                           "id.token.claim": "false", "introspection.token.claim": "true"},
            })
        for _, usuario, nombre, apellido in EQUIPO:
            existente = json.loads(self.kc("get", "users", "-r", "openpulse",
                                          "-q", f"username={usuario}", "-q", "exact=true").stdout)
            if not existente:
                self.kc("create", "users", "-r", "openpulse", "-f", "-", datos={
                    "username": usuario, "firstName": nombre, "lastName": apellido,
                    "email": usuario + "@openpulse.example", "enabled": True, "emailVerified": True,
                    "requiredActions": ["CONFIGURE_TOTP"],
                    "credentials": [{"type": "password", "value": self.config["USERS_PASSWORD"], "temporary": False}],
                })
        cliente_nc = json.loads(self.kc("get", "clients", "-r", "openpulse", "-q", "clientId=nextcloud").stdout)[0]
        return json.loads(self.kc("get", f"clients/{cliente_nc['id']}/client-secret", "-r", "openpulse").stdout)["value"]

    def colaboracion(self, secreto_oidc):
        def instalado():
            salida = self.occ("status", "--output=json", opcional=True)
            try:
                return json.loads(salida.stdout).get("installed") is True
            except ValueError:
                return False
        self.esperar(instalado, "nextcloud")
        disponibles = json.loads(self.occ("app:list", "--output=json").stdout)
        for app in ("spreed", "richdocuments", "user_oidc", "external"):
            if app in disponibles.get("disabled", {}):
                self.occ("app:enable", app)
            elif app not in disponibles.get("enabled", {}):
                print(f"Instalando {app} en Nextcloud…", flush=True)
                self.occ("app:install", app)
        self.occ("app:enable", "user_status")
        self.occ("config:system:set", "allow_local_remote_servers", "--value=true", "--type=boolean")
        self.occ("config:system:set", "debug", "--value=false", "--type=boolean")
        self.occ("config:system:set", "trusted_proxies", "0", "--value=172.16.0.0/12")
        self.occ("config:system:set", "overwrite.cli.url", "--value=" + self.nextcloud)
        self.occ("group:add", "openpulse", opcional=True)
        for usuario, nombre, clave in [(u, f"{n} {a}", self.config["USERS_PASSWORD"]) for _, u, n, a in EQUIPO] + [
            ("asistente", "Asistente OpenPulse", self.config["NC_BOT_PASSWORD"]),
        ]:
            if self.occ("user:info", usuario, opcional=True).returncode:
                self.compose("exec", "-T", "-u", "www-data", "-e", "OC_PASS=" + clave, "nextcloud",
                             "php", "occ", "user:add", "--password-from-env", "--display-name=" + nombre,
                             "--group=openpulse", usuario, silencioso=True)
        self.occ("talk:stun:add", f"{self.ip}:3478", opcional=True)
        self.occ("talk:turn:add", "turn", f"{self.ip}:3478", "udp,tcp",
                 "--secret=" + self.config["TURN_SECRET"], opcional=True)
        if not self.compartir:
            ca = RAIZ / "caddy" / "caddy_root_ca.crt"
            self.compose("cp", "caddy:/data/caddy/pki/authorities/local/root.crt", str(ca))
            self.compose("exec", "-T", "-u", "www-data", "nextcloud", "sh", "-c",
                         "umask 077; cat > /tmp/openpulse-ca.pem", entrada=ca.read_text(), silencioso=True)
            self.occ("security:certificates:import", "/tmp/openpulse-ca.pem")
        self.occ("richdocuments:activate-config", "--wopi-url=" + f"https://{self.dominio}:9443",
                 "--callback-url=http://nextcloud")
        self.occ("config:app:delete", "richdocuments", "public_wopi_url", opcional=True)
        self.occ("user_oidc:provider", "Keycloak", "--clientid=nextcloud", "--clientsecret=" + secreto_oidc,
                 "--discoveryuri=" + self.config["KC_REALM_URL"] + "/.well-known/openid-configuration",
                 "--mapping-uid=preferred_username", "--unique-uid=0",
                 "--check-bearer=1")  # el portal usa el token de Keycloak de la persona para su chat de Talk
        self.occ("theming:config", "name", "OpenPulse AI", opcional=True)
        self.occ("theming:config", "url", self.portal, opcional=True)
        # Apariencia del portal (Nextcloud y Collabora se muestran dentro de el)
        self.compose("cp", str(RAIZ / "portal" / "app" / "static" / "logo.svg"), "nextcloud:/tmp/openpulse-logo.svg", opcional=True)
        for clave in ("logo", "logoheader", "favicon"):
            self.occ("theming:config", clave, "/tmp/openpulse-logo.svg", opcional=True)
        self.occ("theming:config", "color", "#0f8a5f", opcional=True)          # Nextcloud 29
        self.occ("theming:config", "primary_color", "#0f8a5f", opcional=True)  # Nextcloud 30+
        self.occ("theming:config", "background", "backgroundColor", opcional=True)
        self.occ("theming:config", "disable-user-theming", "yes", opcional=True)
        self.occ("app:install", "theming_customcss", opcional=True)
        self.occ("app:enable", "theming_customcss", opcional=True)
        self.compose("exec", "-T", "-u", "www-data", "nextcloud", "php", "occ", "config:app:set", "theming_customcss",
                     "customcss", "--value=" + (RAIZ / "nextcloud" / "tema-portal.css").read_text(encoding="utf-8"),
                     silencioso=True, opcional=True)
        enlace = {"1": {"id": 1, "name": "Portal OpenPulse", "url": self.portal,
                         "lang": "", "type": "link", "device": "", "icon": "external.svg",
                         "groups": [], "redirect": True}}
        self.occ("config:app:set", "external", "sites", "--value=" + json.dumps(enlace, separators=(",", ":")))
        print(f"Portal: {self.portal} · archivos y reuniones: {self.nextcloud}", flush=True)
        if not self.compartir:
            print(f"Certificado público local: {ca}", flush=True)

    def esperar_portal(self):
        def listo():
            return self.compose(
                "exec", "-T", "portal", "python", "-c",
                "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/', timeout=3).close()",
                silencioso=True, opcional=True,
            ).returncode == 0
        self.esperar(listo, "portal", limite=90)

    def bootstrap(self):
        self.verificar_bootstrap()
        self.telefonia()
        self.compose("up", "-d", "--build")
        self.colaboracion(self.identidad())
        self.esperar_portal()

    def actualizar_portal(self):
        servicios = self.compose("ps", "-a", "--services", silencioso=True).stdout.splitlines()
        faltan = {"db", "nextcloud", "keycloak"} - set(servicios)
        if faltan:
            raise RuntimeError("No se halló la instalación existente en ese proyecto: " + ", ".join(sorted(faltan)))
        ids = self.compose("ps", "-a", "-q", "nextcloud", silencioso=True).stdout.splitlines()
        if len(ids) != 1:
            raise RuntimeError("Se esperaba un único contenedor de Nextcloud en el proyecto")
        label = comando("docker", "inspect", "--format",
                        '{{ index .Config.Labels "com.docker.compose.project.working_dir" }}',
                        ids[0], silencioso=True).stdout.strip()
        if Path(label).resolve() != RAIZ:
            raise RuntimeError("Aplica el ZIP en la carpeta de la instalación existente antes de actualizar.")
        self.compose("up", "-d", "--build", "--no-deps", "portal")
        self.esperar_portal()
        print(f"Portal reconstruido en {self.proyecto}. Conserva .env y los volúmenes originales.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=("init-config", "bootstrap", "update-portal", "prepare-telephony"))
    parser.add_argument("--host", help="IPv4 LAN del servidor; requerida para init-config")
    parser.add_argument("--project", help="Nombre exacto del proyecto Compose")
    parser.add_argument("--compartir", action="store_true", help="Usa la configuración privada de Tailscale")
    parser.add_argument("--dominio", help="Nombre DNS .ts.net para la instalación compartida")
    parser.add_argument("--tls-dir", help="Directorio privado con cert.pem y key.pem")
    args = parser.parse_args()
    try:
        config = {} if args.accion == "init-config" else leer_env(ENV_COMPARTIR if args.compartir else ENV)
        proyecto = args.project or os.environ.get("COMPOSE_PROJECT_NAME") or config.get("COMPOSE_PROJECT_NAME", "openpulse")
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", proyecto):
            raise ValueError("Nombre de proyecto Compose inválido")
        if args.accion == "init-config":
            if not args.host:
                parser.error("init-config requiere --host")
            inicializar(args.host, proyecto, compartir=args.compartir, dominio=args.dominio, tls_dir=args.tls_dir)
        else:
            if "HOST_IP" not in config:
                raise ValueError("Configura HOST_IP en .env")
            instalacion = Instalacion(config, proyecto, args.compartir)
            if args.accion == "bootstrap":
                instalacion.bootstrap()
            elif args.accion == "prepare-telephony":
                instalacion.telefonia()
                print("Telefonía preparada. Las credenciales privadas están en asterisk/conf/generado/.")
            else:
                instalacion.actualizar_portal()
    except (ValueError, KeyError, OSError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
