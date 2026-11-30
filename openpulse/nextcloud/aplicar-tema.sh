#!/bin/sh
# Instala los recursos visuales de OpenPulse mediante las interfaces de Nextcloud.
set -eu
D=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
OCC=/var/www/html/occ

php "$OCC" theming:config color "#0f8a5f"
OPENPULSE_LOGO="$D/logo.svg" php <<'PHP'
<?php
require '/var/www/html/lib/base.php';
OC_App::loadApp('theming');
$images = \OCP\Server::get(\OCA\Theming\ImageManager::class);
$defaults = \OCP\Server::get(\OCA\Theming\ThemingDefaults::class);
foreach (['logo', 'logoheader', 'favicon'] as $key) {
    $mime = $images->updateImage($key, getenv('OPENPULSE_LOGO'));
    $defaults->set($key . 'Mime', $mime);
}
PHP

if php "$OCC" app:enable theming_customcss >/dev/null 2>&1 || php "$OCC" app:install theming_customcss; then
    php "$OCC" config:app:set theming_customcss customcss --value="$(cat "$D/tema-portal.css")"
else
    printf '%s\n' 'Logo y color aplicados. Falta instalar theming_customcss para el CSS personalizado.' >&2
    exit 2
fi
printf '%s\n' 'Tema OpenPulse aplicado.'
