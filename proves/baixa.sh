#!/bin/bash
# baixa.sh — baixa la imatge d'OPNsense, en comprova l'empremta escrita aquí i la prepara per a KVM.
set -Eeuo pipefail
VERSIO=26.7
SHA256=28d5e2f37e40d87468a924e3006ef10e2ddc6de485b85333d9e3958c84d0cb9d
F=OPNsense-$VERSIO-nano-amd64.img.bz2
AQUI=$(cd "$(dirname "$0")" && pwd)
mkdir -p /tmp/lab && cd /tmp/lab
for m in https://mirror.ams1.nl.leaseweb.net/opnsense https://mirror.dns-root.de/opnsense https://pkg.opnsense.org; do
  curl -fsSL --retry 2 -o "$F" "$m/releases/$VERSIO/$F" && break
done
echo "$SHA256  $F" | sha256sum -c
# La signatura es comprova amb el mateix guió que fa servir l'alumnat, i la clau es baixa d'un altre mirall.
A=https://mirror.ams1.nl.leaseweb.net/opnsense/releases/$VERSIO B=https://mirror.dns-root.de/opnsense/releases/$VERSIO
curl -fsSLO "$A/OPNsense-$VERSIO-checksums-amd64.sha256" -O "$A/${F%.bz2}.sig"
curl -fsSL -o A.pub "$A/OPNsense-$VERSIO.pub"; curl -fsSL -o B.pub "$B/OPNsense-$VERSIO.pub"
cmp A.pub B.pub
"$AQUI/../exemples/verifica.sh" "/tmp/lab/$F" /tmp/lab/B.pub
rm "$F"
qemu-img convert -O qcow2 "${F%.bz2}" base.qcow2 && rm "${F%.bz2}"
qemu-img resize -q base.qcow2 12G
