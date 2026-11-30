#!/bin/sh
# =============================================================================
# OpenPulse AI - Aplica la QoS de operacion y MUESTRA su estado real:
#   - Colas HTB por clase DiffServ (perfil "produccion" de qos_tc.sh)
#   - Marcado DSCP con nftables: voz EF (46), senalizacion CS5 (40), video AF41 (34)
# El experimento A/B con medicion real (perdida, jitter, MOS) esta en:
#   scripts\4_qos_experimento_real.ps1
# =============================================================================
IFACE=${1:-eth0}

sh /opt/openpulse/scripts/qos_tc.sh produccion "$IFACE"

nft delete table ip openpulse_qos 2>/dev/null || true
nft -f - << 'NFT_EOF'
table ip openpulse_qos {
    chain postrouting {
        type filter hook postrouting priority mangle; policy accept;
        udp sport 10000-10100 ip dscp set ef counter comment "Voz RTP/SRTP -> DSCP EF (46)"
        tcp sport { 5060, 5061, 8088, 8089 } ip dscp set cs5 counter comment "SIP / SIP-TLS / WSS -> DSCP CS5 (40)"
        udp sport 3478 ip dscp set af41 counter comment "Video WebRTC TURN -> DSCP AF41 (34)"
    }
}
NFT_EOF

echo "========================================================================"
echo " [OpenPulse AI] QoS DE OPERACION APLICADA - CONTADORES REALES"
echo "========================================================================"
tc -s class show dev "$IFACE"
echo "------------------------------------------------------------------------"
nft list table ip openpulse_qos
echo "========================================================================"
