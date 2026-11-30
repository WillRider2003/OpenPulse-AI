#!/bin/sh
# OpenPulse AI - Gestion del firewall de la central
# Uso: seguridad_nft.sh base|con_antiflood|sin_antiflood|estado
D=/opt/openpulse/scripts
case "$1" in
  base)
    if ! nft list table inet openpulse_security >/dev/null 2>&1; then
      tr -d '\r' < "$D/nft_seguridad.nft" | nft -f - && tr -d '\r' < "$D/nft_antiflood.nft" | nft -f -
    fi ;;
  con_antiflood) nft flush chain inet openpulse_security antiflood && tr -d '\r' < "$D/nft_antiflood.nft" | nft -f - ;;
  sin_antiflood) nft flush chain inet openpulse_security antiflood ;;
  estado) nft list table inet openpulse_security ;;
  *) echo "Uso: $0 base|con_antiflood|sin_antiflood|estado" >&2; exit 1 ;;
esac
