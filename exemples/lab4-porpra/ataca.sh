#!/usr/bin/env bash
# Lab 4: atacs senzills per saber si el tallafocs fa la seva feina. NOMÉS al laboratori aïllat i contra màquines teves.
#
#   ./ataca.sh kali     des d'internet
#   ./ataca.sh web01    des del servidor web, com si ja l'haguessin compromès
#   ./ataca.sh pc01     des de l'equip d'una persona de l'empresa
#
# Cada línia diu PASSA (l'atac ha funcionat) o ATURAT. Cal: curl, netcat, sshpass i dig.
set -u
FW=${FW:-10.0.0.2} PC=${PC:-192.168.10.20} KALI=${KALI:-10.0.0.66} FW_DMZ=${FW_DMZ:-172.16.0.1}
CLAU_DE_FABRICA=opnsense

prova() {
  local nom=$1
  shift
  if timeout 12 "$@" >/dev/null 2>&1; then printf 'PASSA    %s\n' "$nom"; else printf 'ATURAT   %s\n' "$nom"; fi
}

case ${1:-} in
  kali)
    prova "1. entrar al tallafocs per SSH amb la contrasenya de fàbrica" \
      sshpass -p "$CLAU_DE_FABRICA" ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=5 "root@$FW" id
    prova "2. arribar a l'escriptori remot d'un PC" nc -zw4 "$FW" 3389
    prova "3. escanejar la web amb un programa conegut" \
      curl -sfm 8 -A 'Mozilla/5.0 (compatible; Nmap Scripting Engine; https://nmap.org/book/nse.html)' "http://$FW/"
    prova "4. demanar /etc/passwd a la web" curl -sfm 8 "http://$FW/?pagina=../../../../etc/passwd"
    ;;
  web01)
    prova "5. saltar de la DMZ a un PC de la LAN" nc -zw4 "$PC" 445
    prova "6. obrir una porta cap a l'atacant" nc -zw4 "$KALI" 4444
    prova "7. arribar a l'administració del tallafocs" bash -c "nc -zw4 $FW_DMZ 22 || nc -zw4 $FW_DMZ 80 || nc -zw4 $FW_DMZ 443"
    ;;
  pc01)
    prova "8. treure dades per un DNS de fora" bash -c '[ -n "$(dig +short +time=3 +tries=1 @9.9.9.9 opnsense.org | grep -v ";")" ]'
    ;;
  *)
    sed -n '2,9s/^# \{0,1\}//p' "$0"
    exit 2
    ;;
esac
