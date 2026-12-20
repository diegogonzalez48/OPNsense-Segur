#!/usr/bin/env bash
# Comprova una imatge d'OPNsense: la suma de la descàrrega i la signatura de la imatge.
#
#   ./verifica.sh OPNsense-26.7-dvd-amd64.iso.bz2 OPNsense-26.7.pub
#
# Al mateix directori hi ha d'haver el fitxer de sumes (…-checksums-amd64.sha256) i la signatura (….iso.sig), del mateix mirall.
# La clau pública (.pub) compara-la abans amb la de l'anunci de la versió: un mirall compromès també pot canviar la clau.
set -euo pipefail

[[ $# -eq 2 ]] || { sed -n '2,8s/^# \{0,1\}//p' "$0"; exit 2; }
comprimida=$1 clau=$2 imatge=${1%.bz2}
versio=$(cut -d- -f2 <<<"$(basename "$imatge")")

cd "$(dirname "$comprimida")"
grep -F "($(basename "$comprimida"))" "OPNsense-$versio-checksums-amd64.sha256" | sha256sum --check -
[[ -f $imatge ]] || bunzip2 --keep "$(basename "$comprimida")"
signatura=$(mktemp)
trap 'rm -f "$signatura"' EXIT
openssl base64 -d -in "$(basename "$imatge").sig" -out "$signatura"
openssl dgst -sha256 -verify "$clau" -signature "$signatura" "$(basename "$imatge")"
