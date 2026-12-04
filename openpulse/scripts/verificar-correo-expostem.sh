#!/bin/sh
set -eu
cd "$(dirname "$0")/.."

db="openpulse-cont-db-$$"
id="openpulse-cont-id-$$"
mail="openpulse-cont-mail-$$"
red="openpulse-cont-net-$$"
portal_imagen="${PORTAL_QA_IMAGE:-openpulse-lab-portal}"
tls=$(mktemp -d "${TMPDIR:-/tmp}/openpulse-cont-smtp.XXXXXX")
cleanup() {
  docker rm -f "$id" "$db" "$mail" >/dev/null 2>&1 || :
  docker network rm "$red" >/dev/null 2>&1 || :
  rm -f "$tls/cert.pem" "$tls/key.pem"
  rmdir "$tls"
}
trap cleanup EXIT
openssl req -x509 -newkey rsa:2048 -nodes -keyout "$tls/key.pem" -out "$tls/cert.pem" -days 1 -subj '/CN=qa-mail' -addext 'subjectAltName=DNS:qa-mail' 2>/dev/null
docker network create --internal "$red" >/dev/null
docker run -d --name "$mail" --network "$red" --network-alias qa-mail   -v "$tls:/qa-tls:ro" -e MP_SMTP_TLS_CERT=/qa-tls/cert.pem -e MP_SMTP_TLS_KEY=/qa-tls/key.pem axllent/mailpit:v1.24.2 >/dev/null
passdb=$(openssl rand -hex 18)
clave=$(openssl rand -hex 18)
docker run -d --name "$db" --network "$red" --network-alias qa-db   -e POSTGRES_DB=keycloak -e POSTGRES_USER=keycloak -e POSTGRES_PASSWORD="$passdb" postgres:16.4-alpine >/dev/null
for _ in 1 2 3 4 5 6 7 8 9 10; do
  if docker exec "$db" pg_isready -U keycloak -d keycloak >/dev/null; then break; fi
  sleep 1
done
docker run -d --name "$id" --network "$red" --network-alias qa-keycloak   -e JAVA_OPTS_KC_HEAP="-Xms128m -Xmx350m" -e KC_DB=postgres -e KC_DB_URL=jdbc:postgresql://qa-db:5432/keycloak   -e KC_DB_USERNAME=keycloak -e KC_DB_PASSWORD="$passdb"   -e KC_HTTP_ENABLED=true -e KC_HOSTNAME=http://qa-keycloak:8080 -e KC_HOSTNAME_STRICT=true   -e KC_BOOTSTRAP_ADMIN_USERNAME=qa-admin -e KC_BOOTSTRAP_ADMIN_PASSWORD="$clave" quay.io/keycloak/keycloak:26.0.5 start >/dev/null
docker run --rm -i --network "$red" -e QA_ADMIN="$clave" -e KC_BACKCHANNEL_URL=http://qa-keycloak:8080/realms/openpulse   -e PORTAL_SECRET=aislado -e PORTAL_DATA_DIR=/tmp/openpulse-qa-data -e OPENPULSE_CORREO_HOST=qa-mail   -e OPENPULSE_CORREO_PUERTO=1025 -e OPENPULSE_CORREO_REMITENTE=qa@example.net -e SSL_CERT_FILE=/qa-tls/cert.pem   -v "$tls/cert.pem:/qa-tls/cert.pem:ro" "$portal_imagen" python - < portal/tests/correo_integracion.py
