#!/usr/bin/env bash
# Crea una autoritat petita i el certificat de log01. L'autoritat (ca.crt) s'importa a OPNsense: System ‣ Trust ‣ Authorities.
set -euo pipefail
nom=${1:?Ús: ./certificat.sh log01.empresa.lab}
cd "$(dirname "$0")"
[[ -e certs/ca.crt ]] && { echo "certs/ ja existeix: no toco res"; exit 1; }
mkdir -m 755 -p certs
umask 077
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 1825 -subj "/CN=CA registres" \
  -addext "basicConstraints=critical,CA:TRUE,pathlen:0" -addext "keyUsage=critical,keyCertSign,cRLSign" -keyout certs/ca.key -out certs/ca.crt 2>/dev/null
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 397 -subj "/CN=$nom" -CA certs/ca.crt -CAkey certs/ca.key \
  -addext "basicConstraints=critical,CA:FALSE" -addext "subjectAltName=DNS:$nom" -addext "extendedKeyUsage=serverAuth" -keyout certs/log01.key -out certs/log01.crt 2>/dev/null
chmod 644 certs/*.crt certs/log01.key # Alloy no corre com a root; el directori de fora ha de ser privat
echo "Fet. Desa certs/ca.key fora d'aquest equip."
