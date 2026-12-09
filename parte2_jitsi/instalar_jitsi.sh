#!/usr/bin/env bash
# =====================================================================
# instalar_jitsi.sh · CUY6142 · Práctica ET (Forma A) · Parte 2
# Instala Jitsi Meet en una instancia EC2 Ubuntu (AWS Academy Learner Lab).
#
# Uso (dentro de la EC2, conectado por SSH):
#   chmod +x instalar_jitsi.sh
#   sudo ./instalar_jitsi.sh 54-12-34-56.sslip.io     <- tu dominio
#
# ¿Dominio? Jitsi necesita un nombre DNS. Sin comprar uno, usa sslip.io:
#   si tu IP pública es 54.12.34.56  ->  54-12-34-56.sslip.io
#   (asigna una Elastic IP para que no cambie al reiniciar el laboratorio).
#
# NOTA: la guía oficial de Jitsi (2026) soporta Ubuntu 24.04 o superior.
# La pauta pide 22.04; el script funciona en ambas, pero si puedes, elige
# 24.04 y menciónalo en el informe como decisión técnica justificada.
# =====================================================================
set -euo pipefail

DOMINIO="${1:-}"
if [[ -z "$DOMINIO" ]]; then
  echo "Uso: sudo $0 <dominio>   (ej. 54-12-34-56.sslip.io)"; exit 1
fi

echo ">> 1. Nombre del servidor = $DOMINIO"
hostnamectl set-hostname "$DOMINIO"
grep -q "$DOMINIO" /etc/hosts || echo "127.0.0.1 $DOMINIO" >> /etc/hosts

echo ">> 2. Paquetes previos (servidor web nginx incluido)"
apt-get update
apt-get install -y gnupg2 nginx-full curl apt-transport-https lsb-release software-properties-common
add-apt-repository -y universe

echo ">> 3. Repositorio de Prosody (servidor XMPP que usa Jitsi para señalización y chat)"
curl -sL https://prosody.im/files/prosody-debian-packages.key -o /usr/share/keyrings/prosody-debian-packages.key
echo "deb [signed-by=/usr/share/keyrings/prosody-debian-packages.key] http://packages.prosody.im/debian $(lsb_release -sc) main" \
  > /etc/apt/sources.list.d/prosody-debian-packages.list

echo ">> 4. Repositorio estable de Jitsi"
curl -sL https://download.jitsi.org/jitsi-key.gpg.key | gpg --dearmor > /usr/share/keyrings/jitsi-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/jitsi-keyring.gpg] https://download.jitsi.org stable/" \
  > /etc/apt/sources.list.d/jitsi-stable.list
apt-get update

echo ">> 5. Firewall local (además del Security Group de AWS)"
ufw allow 22/tcp; ufw allow 80/tcp; ufw allow 443/tcp
ufw allow 10000/udp; ufw allow 3478/udp; ufw allow 5349/tcp
ufw --force enable

echo ">> 6. Instalar Jitsi Meet sin preguntas (certificado Let's Encrypt)"
echo "jitsi-videobridge2 jitsi-videobridge/jvb-hostname string $DOMINIO" | debconf-set-selections
echo "jitsi-meet-web-config jitsi-meet/cert-choice select Let's Encrypt certificates" | debconf-set-selections
echo "jitsi-meet-web-config jitsi-meet/email string correo@ejemplo.com" | debconf-set-selections
DEBIAN_FRONTEND=noninteractive apt-get install -y jitsi-meet

echo ">> 7. Opciones de la reunión en config.js"
CFG="/etc/jitsi/meet/$DOMINIO-config.js"
# Cifrado extremo a extremo: habilita el interruptor E2EE en "Opciones de seguridad"
grep -q "e2ee:" "$CFG" || sed -i "s#^var config = {#var config = {\n    e2ee: { disabled: false },#" "$CFG"
# Pantalla previa (prejoin) para revisar cámara/micrófono antes de entrar
grep -q "prejoinConfig:" "$CFG" || sed -i "s#^var config = {#var config = {\n    prejoinConfig: { enabled: true },#" "$CFG"

echo ">> 8. Sala de espera (lobby): verificar que el módulo esté activo en Prosody"
grep -n "muc_lobby_rooms\|lobby" "/etc/prosody/conf.avail/$DOMINIO.cfg.lua" || \
  echo "   (no aparece 'muc_lobby_rooms': revisa la configuración de Prosody)"

systemctl restart prosody jicofo jitsi-videobridge2 nginx
echo
echo "LISTO. Abre https://$DOMINIO en el navegador y crea una sala."
echo "Contraseña, sala de espera y E2EE se activan en: (escudo) Opciones de seguridad."
