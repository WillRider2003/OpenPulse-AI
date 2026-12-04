#!/bin/sh
set -e

CERT_DIR="/etc/asterisk/keys"
mkdir -p "$CERT_DIR"

# Generar certificado TLS de Autoridad Interna para SIP-TLS (:5061) y WebRTC WSS (:8089)
# La carpeta de claves se monta de forma persistente. Conserva el par anterior si existe.
if [ -s "$CERT_DIR/asterisk.crt" ] && [ -s "$CERT_DIR/asterisk.key" ]; then
    :
elif [ -e "$CERT_DIR/asterisk.crt" ] || [ -e "$CERT_DIR/asterisk.key" ]; then
    echo "[OpenPulse AI] Par TLS incompleto; restaura el respaldo de las claves." >&2
    exit 1
else
    umask 077
    SAN="DNS:openpulse.local"
    if [ -n "${ASTERISK_HOST_IP:-}" ]; then
        SAN="$SAN,IP:$ASTERISK_HOST_IP"
    fi
    openssl req -x509 -nodes -newkey rsa:2048 \
        -keyout "$CERT_DIR/asterisk.key" -out "$CERT_DIR/asterisk.crt" -days 365 \
        -subj "/CN=openpulse.local" -addext "subjectAltName=$SAN" 2>/dev/null
fi
umask 077
cat "$CERT_DIR/asterisk.crt" "$CERT_DIR/asterisk.key" > "$CERT_DIR/asterisk.pem"
cp "$CERT_DIR/asterisk.crt" "$CERT_DIR/ca.crt"
chown -R asterisk:asterisk "$CERT_DIR" 2>/dev/null || true
chmod 600 "$CERT_DIR/asterisk.key" "$CERT_DIR/asterisk.pem"
umask 022

# Normalizar finales de linea en scripts si se montaron desde Windows
if [ -d /opt/openpulse/scripts ]; then
    sed -i 's/\r$//' /opt/openpulse/scripts/*.sh 2>/dev/null || true
    chmod +x /opt/openpulse/scripts/*.sh 2>/dev/null || true
    if [ -f /opt/openpulse/scripts/sla_exporter.py ]; then
        python3 /opt/openpulse/scripts/sla_exporter.py >/var/log/openpulse_sla_exporter.log 2>&1 &
    fi
fi

# Firewall de la central (lista negra + limite de tasa SIP por IP) desde el arranque
sh /opt/openpulse/scripts/seguridad_nft.sh base >/dev/null 2>&1 || echo "[OpenPulse AI] Aviso: no se pudo aplicar nftables"

# fail2ban real: bloquea IPs con fallos de autenticacion SIP o escaneos de extensiones (filtro 'asterisk')
if [ -d /opt/openpulse/fail2ban ] && command -v fail2ban-client >/dev/null 2>&1; then
    GW=$(ip route | awk '/default/ {print $3; exit}')
    sed -e 's/\r$//' -e "s#__IGNORAR__#${GW} 192.168.65.0/24#" /opt/openpulse/fail2ban/jail.local > /etc/fail2ban/jail.d/openpulse.local
    sed 's/\r$//' /opt/openpulse/fail2ban/openpulse-nft.conf > /etc/fail2ban/action.d/openpulse-nft.conf
    mkdir -p /var/run/fail2ban /var/log/asterisk
    touch /var/log/asterisk/messages.log
    rm -f /var/run/fail2ban/fail2ban.sock
    fail2ban-client -x start >/var/log/fail2ban-arranque.log 2>&1 || echo "[OpenPulse AI] Aviso: fail2ban no arranco (ver /var/log/fail2ban-arranque.log)"
fi

# Conserva el archivo SIP original montado en modo lectura.
if [ -r /opt/openpulse/pjsip.base.conf ]; then
    umask 077
    python3 - <<'PYTHON'
import base64
import hmac
import os
from pathlib import Path

base = Path("/opt/openpulse/pjsip.base.conf").read_text()
destino = Path("/etc/asterisk/pjsip.conf")
destino.write_text(base.rstrip() + "\n")
secreto = os.environ.get("TURN_SECRET")
if secreto:
    ext = "1099"
    firma = hmac.digest(secreto.encode(), f"sip-web:{ext}".encode(), "sha256")
    clave = base64.b64encode(firma).decode()[:24].translate(str.maketrans("+/=", "xxx"))
    with destino.open("a") as config:
        config.write(f"""
[w{ext}]
type=endpoint
context=emergencias-recepcion
allow_transfer=no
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
callerid="Administración OpenPulse" <{ext}>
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
    contextos = Path("/etc/asterisk/openpulse-equipos.conf")
    with destino.open("a") as config, contextos.open("w") as rutas:
        for numero in range(1100, 1120):
            ext = str(numero)
            firma = hmac.digest(secreto.encode(), f"sip-web:{ext}".encode(), "sha256")
            clave = base64.b64encode(firma).decode()[:24].translate(str.maketrans("+/=", "xxx"))
            config.write(f"""
[w{ext}]
type=endpoint
context=equipo-web-{ext}
allow_transfer=no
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
callerid="OpenPulse {ext}" <{ext}>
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
            rutas.write(f"""
[equipo-web-{ext}]
exten => _X.,1,Set(CURLOPT(conntimeout)=2)
 same => n,Set(CURLOPT(httptimeout)=3)
 same => n,GotoIf($["${{CURL(http://portal:8000/interno/telefonia/extension/{ext})}}" = "1"]?permitir)
 same => n,Hangup(21)
 same => n(permitir),Goto(internos,${{EXTEN}},1)
""")
PYTHON
    chown asterisk:asterisk /etc/asterisk/pjsip.conf
    chmod 600 /etc/asterisk/pjsip.conf
    if [ -e /etc/asterisk/openpulse-equipos.conf ]; then chown asterisk:asterisk /etc/asterisk/openpulse-equipos.conf; fi
    umask 022
fi

exec asterisk -f -vvv
