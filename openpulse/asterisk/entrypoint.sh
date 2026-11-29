#!/bin/sh
set -e

CERT_DIR="/etc/asterisk/keys"
mkdir -p "$CERT_DIR"

# Generar certificado TLS de Autoridad Interna para SIP-TLS (:5061) y WebRTC WSS (:8089)
if [ ! -f "$CERT_DIR/asterisk.pem" ]; then
    echo "[OpenPulse AI] Generando certificados X.509 para SIP-TLS (puerto 5061) y WSS (8089)..."
    openssl req -x509 -nodes -newkey rsa:2048 \
        -keyout "$CERT_DIR/asterisk.key" \
        -out "$CERT_DIR/asterisk.crt" \
        -days 365 \
        -subj "/C=PE/ST=Lima/L=Lima/O=OpenPulse AI - PUCP TEL139/OU=Telefonia IP Segura/CN=openpulse.local" 2>/dev/null
    cat "$CERT_DIR/asterisk.crt" "$CERT_DIR/asterisk.key" > "$CERT_DIR/asterisk.pem"
    cp "$CERT_DIR/asterisk.crt" "$CERT_DIR/ca.crt"
    chown -R asterisk:asterisk "$CERT_DIR" 2>/dev/null || true
    chmod 600 "$CERT_DIR"/*
fi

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

exec asterisk -f -vvv
