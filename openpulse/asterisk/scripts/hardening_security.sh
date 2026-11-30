#!/bin/sh
# =============================================================================
# OpenPulse AI - Endurecimiento de la central: aplica y MUESTRA el estado real
# (sin valores simulados). La prueba de ataque real "antes vs despues" esta en:
#   scripts\5_seguridad_hacking_etico_real.ps1
# =============================================================================
echo "========================================================================"
echo " [OpenPulse AI] ENDURECIMIENTO DE LA CENTRAL - ESTADO REAL"
echo "========================================================================"

sh /opt/openpulse/scripts/seguridad_nft.sh base

echo ""
echo ">>> 1. Senalizacion cifrada: handshake TLS real contra SIP-TLS (:5061)"
openssl s_client -connect 127.0.0.1:5061 </dev/null 2>/dev/null | grep -E "subject=|Protocol|Cipher" || echo "    [!] SIP-TLS no responde"

echo ""
echo ">>> 2. fail2ban (bloqueo automatico tras 3 fallos de autenticacion SIP en 10 min)"
fail2ban-client status asterisk 2>/dev/null || echo "    [!] fail2ban no esta activo (revisa /var/log/fail2ban-arranque.log)"

echo ""
echo ">>> 3. Firewall nftables: lista negra + limite de 30 mensajes SIP/s por IP (contadores reales)"
sh /opt/openpulse/scripts/seguridad_nft.sh estado

echo ""
echo ">>> 4. Plan de marcacion: contexto [default] bloqueado y solo extensiones autenticadas"
asterisk -rx "dialplan show default" 2>/dev/null | grep -E "=>|BLOQUEO" | head -3
echo "========================================================================"
