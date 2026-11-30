#!/bin/sh
# =============================================================================
# OpenPulse AI - Perfiles de colas (tc) para el experimento A/B y la operacion
# Uso: qos_tc.sh fifo|qos|produccion [interfaz] [cuello_de_botella_mbit]
#   fifo        : enlace limitado con UNA sola cola FIFO (sin QoS)
#   qos         : mismo enlace limitado, con HTB y prioridad estricta para la voz EF
#   produccion  : configuracion de operacion (HTB por clases DiffServ, 100 Mbit)
# =============================================================================
MODO=${1:-produccion}
IF=${2:-eth0}
BW=${3:-10}

tc qdisc del dev "$IF" root 2>/dev/null || true

case "$MODO" in
  fifo)
    tc qdisc add dev "$IF" root handle 1: htb default 10
    tc class add dev "$IF" parent 1: classid 1:1 htb rate ${BW}mbit ceil ${BW}mbit
    tc class add dev "$IF" parent 1:1 classid 1:10 htb rate ${BW}mbit ceil ${BW}mbit
    tc qdisc add dev "$IF" parent 1:10 handle 10: pfifo limit 100
    ;;
  qos)
    RESTO=$((BW - 3))
    tc qdisc add dev "$IF" root handle 1: htb default 50
    tc class add dev "$IF" parent 1: classid 1:1 htb rate ${BW}mbit ceil ${BW}mbit
    tc class add dev "$IF" parent 1:1 classid 1:10 htb rate 2mbit ceil ${BW}mbit prio 1          # Voz EF
    tc class add dev "$IF" parent 1:1 classid 1:30 htb rate 1mbit ceil ${BW}mbit prio 2          # Senalizacion CS5
    tc class add dev "$IF" parent 1:1 classid 1:50 htb rate ${RESTO}mbit ceil ${BW}mbit prio 4   # Mejor esfuerzo
    tc qdisc add dev "$IF" parent 1:10 handle 10: pfifo limit 100
    tc qdisc add dev "$IF" parent 1:50 handle 50: pfifo limit 100
    tc filter add dev "$IF" protocol ip parent 1:0 prio 1 u32 match ip tos 0xb8 0xfc flowid 1:10
    tc filter add dev "$IF" protocol ip parent 1:0 prio 2 u32 match ip tos 0xa0 0xfc flowid 1:30
    ;;
  produccion)
    tc qdisc add dev "$IF" root handle 1: htb default 50 r2q 100
    tc class add dev "$IF" parent 1: classid 1:1 htb rate 100mbit ceil 100mbit burst 15k cburst 15k
    tc class add dev "$IF" parent 1:1 classid 1:10 htb rate 10mbit ceil 20mbit prio 1 burst 15k cburst 15k   # Voz EF
    tc class add dev "$IF" parent 1:1 classid 1:20 htb rate 35mbit ceil 60mbit prio 2 burst 15k cburst 15k   # Video AF41
    tc class add dev "$IF" parent 1:1 classid 1:30 htb rate 5mbit ceil 10mbit prio 2 burst 15k cburst 15k    # Senalizacion CS5
    tc class add dev "$IF" parent 1:1 classid 1:40 htb rate 30mbit ceil 80mbit prio 3 burst 15k cburst 15k   # Datos AF21
    tc class add dev "$IF" parent 1:1 classid 1:50 htb rate 20mbit ceil 100mbit prio 4 burst 15k cburst 15k  # Mejor esfuerzo
    tc filter add dev "$IF" protocol ip parent 1:0 prio 1 u32 match ip tos 0xb8 0xfc flowid 1:10
    tc filter add dev "$IF" protocol ip parent 1:0 prio 2 u32 match ip tos 0xa0 0xfc flowid 1:30
    tc filter add dev "$IF" protocol ip parent 1:0 prio 2 u32 match ip tos 0x88 0xfc flowid 1:20
    tc filter add dev "$IF" protocol ip parent 1:0 prio 3 u32 match ip tos 0x48 0xfc flowid 1:40
    ;;
  *)
    echo "Uso: $0 fifo|qos|produccion [interfaz] [mbit]" >&2
    exit 1
    ;;
esac
echo "[OK] Perfil de colas '$MODO' aplicado en $IF"
