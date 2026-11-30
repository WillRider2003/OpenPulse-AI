#!/bin/sh
# Aplica la apariencia del portal en una instalacion ya existente (setup.py lo hace en una nueva).
# Uso: docker compose cp nextcloud/. nextcloud:/tmp/openpulse-tema/  y luego
#      docker compose exec -u www-data nextcloud sh /tmp/openpulse-tema/aplicar-tema.sh
set -e
D=/tmp/openpulse-tema
for clave in logo logoheader favicon; do php occ theming:config "$clave" "$D/logo.svg"; done
# Nextcloud 29 usa la clave "color"; las versiones nuevas, "primary_color"
php occ theming:config color "#0f8a5f" 2>/dev/null || php occ theming:config primary_color "#0f8a5f"
php occ theming:config background backgroundColor || true
php occ theming:config disable-user-theming yes
php occ app:install theming_customcss || php occ app:enable theming_customcss
php occ config:app:set theming_customcss customcss --value="$(cat "$D/tema-portal.css")"
echo "Tema OpenPulse aplicado"
