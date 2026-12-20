#!/usr/bin/env bash
# Crea una autoritat petita i dos certificats: el de log01 i el que farà servir el tallafocs per identificar-se.
set -euo pipefail
nom=${1:?Ús: ./certificat.sh log01.empresa.lab}
cd "$(dirname "$0")"
[[ -e certs/ca.crt ]] && { echo "certs/ ja existeix: no toco res"; exit 1; }
mkdir -m 755 -p certs
umask 077
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 1825 -subj "/CN=CA registres" \
  -addext "basicConstraints=critical,CA:TRUE,pathlen:0" -addext "keyUsage=critical,keyCertSign,cRLSign" -keyout certs/ca.key -out certs/ca.crt 2>/dev/null
# log01 demostra qui és, i el tallafocs també: així ningú més no hi pot escriure registres falsos.
fes() { # fitxer, nom, ús
  openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 397 -subj "/CN=$2" -CA certs/ca.crt -CAkey certs/ca.key \
    -addext "basicConstraints=critical,CA:FALSE" -addext "subjectAltName=DNS:$2" -addext "extendedKeyUsage=$3" -keyout "certs/$1.key" -out "certs/$1.crt" 2>/dev/null
}
fes log01 "$nom" serverAuth
fes fw01 "fw01.${nom#*.}" clientAuth
chmod 644 certs/*.crt certs/log01.key # Alloy no corre com a root
echo "Fet. A OPNsense hi van ca.crt, fw01.crt i fw01.key. Desa certs/ca.key fora d'aquest equip."
